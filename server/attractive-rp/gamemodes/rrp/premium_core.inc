// RUSSIA RP premium adapter for the separate Attractive RP project.
// CP1251. No runtime DDL, legacy-wallet writes, payment-provider calls or timers.
#if defined _RRP_PREMIUM_CORE_INCLUDED
    #endinput
#endif
#define _RRP_PREMIUM_CORE_INCLUDED
#define RRP_COIN_MAX (1000000000)
#define RRP_COUNTER_MAX (1000000000)
#define RRP_MASK_MAX (1073741823)
#define RRP_REV_MAX (1000000000)

enum E_RRP_PROFILE
{
    rpAccount,
    rpWallet,
    rpRevision,
    rpVip,
    rpTitles,
    rpTitle,
    rpColors,
    rpColor,
    rpWardrobe,
    rpSkin,
    rpGarage,
    rpClaims,
    rpSeason,
    rpSeasonXP,
    rpSeasonFree,
    rpSeasonPaid,
    rpSeasonPass,
    rpDailyDay,
    rpDailyMinutes,
    rpDailyClaim,
    rpTotalMinutes,
    rpDailyDrive,
    rpDailyWalk,
    rpQuests
};
new rrpProfile[MAX_PLAYERS][E_RRP_PROFILE];
static bool:rrpStorageReady;
static bool:rrpTransactionOpen;
static rrpTransactionConnection;
static rrpTransactionToken;
static bool:rrpLoaded[MAX_PLAYERS];
static bool:rrpBusy[MAX_PLAYERS];
static bool:rrpUncertain[MAX_PLAYERS];
static rrpSession[MAX_PLAYERS];
static const rrpColumns[E_RRP_PROFILE][24] =
{
    "account_id", "coins", "revision", "vip", "titles", "active_title",
    "colors", "active_color", "wardrobe", "active_skin", "garage", "claims",
    "season", "season_xp", "season_free", "season_paid", "season_pass",
    "daily_day", "daily_minutes", "daily_claim", "total_minutes",
    "daily_drive", "daily_walk", "quests"
};
static const rrpSelectColumns[] = "account_id,coins,revision,vip,titles,active_title,colors,active_color,wardrobe,active_skin,garage,claims,season,season_xp,season_free,season_paid,season_pass,daily_day,daily_minutes,daily_claim,total_minutes,daily_drive,daily_walk,quests";

stock RRPSeason() return gettime() / 2592000;
stock RRPToday() return (gettime() + 10800) / 86400;

stock bool:RRPIdentity(playerid, account, session)
{
    return playerid >= 0 && playerid < MAX_PLAYERS && IsPlayerConnected(playerid)
        && gPlayerLogged[playerid] && PlayerInfo[playerid][pID] == account
        && account > 0 && rrpSession[playerid] == session;
}

stock bool:RRPValid(const profile[E_RRP_PROFILE])
{
    if(profile[rpAccount] <= 0 || profile[rpWallet] < 0 || profile[rpWallet] > RRP_COIN_MAX
        || profile[rpRevision] < 0 || profile[rpRevision] > RRP_REV_MAX) return false;
    for(new E_RRP_PROFILE:i = rpVip; i < E_RRP_PROFILE; i++)
        if(profile[i] < 0) return false;
    if(profile[rpSeason] > RRP_COUNTER_MAX || profile[rpSeasonXP] > RRP_COUNTER_MAX
        || profile[rpDailyDay] > RRP_COUNTER_MAX || profile[rpDailyMinutes] > RRP_COUNTER_MAX
        || profile[rpTotalMinutes] > RRP_COUNTER_MAX || profile[rpDailyDrive] > RRP_COUNTER_MAX
        || profile[rpDailyWalk] > RRP_COUNTER_MAX) return false;
    if(profile[rpVip] > 3 || profile[rpSeasonPass] > 1 || profile[rpTitle] > 30
        || profile[rpColor] > 30 || profile[rpSkin] > 20000) return false;
    return profile[rpTitles] <= RRP_MASK_MAX && profile[rpColors] <= RRP_MASK_MAX
        && profile[rpWardrobe] <= RRP_MASK_MAX && profile[rpGarage] <= RRP_MASK_MAX
        && profile[rpClaims] <= RRP_MASK_MAX && profile[rpSeasonFree] <= RRP_MASK_MAX
        && profile[rpSeasonPaid] <= RRP_MASK_MAX && profile[rpDailyClaim] <= RRP_MASK_MAX
        && profile[rpQuests] <= RRP_MASK_MAX;
}

stock bool:RRPReady(playerid)
{
    return playerid >= 0 && playerid < MAX_PLAYERS && rrpStorageReady
        && rrpLoaded[playerid] && !rrpBusy[playerid] && !rrpUncertain[playerid]
        && RRPIdentity(playerid, rrpProfile[playerid][rpAccount], rrpSession[playerid])
        && RRPValid(rrpProfile[playerid]);
}

stock RRPReset(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return 0;
    rrpSession[playerid]++;
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) rrpProfile[playerid][i] = 0;
    rrpLoaded[playerid] = false;
    rrpBusy[playerid] = false;
    rrpUncertain[playerid] = false;
    return 1;
}

// Only synchronous queries on connects are used in a transaction. These helpers
// own/delete their caches; call RRPLoad after the base login-cache reads finish.
stock bool:RRPExec(query[], bool:one_row = false)
{
    new Cache:result = mysql_query(connects, query, true);
    new bool:ok = !mysql_errno(connects) && cache_is_valid(result, connects);
    if(ok && (cache_warning_count(connects) != 0 || (one_row && cache_affected_rows(connects) != 1))) ok = false;
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    return ok;
}

stock bool:RRPScalar(query[], expected)
{
    new Cache:result = mysql_query(connects, query, true);
    new bool:ok = !mysql_errno(connects) && cache_is_valid(result, connects);
    if(ok) ok = cache_get_row_count(connects) == 1 && cache_get_field_content_int(0, "n", connects) == expected;
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    return ok;
}

stock bool:RRPBarrier()
{
    // Also used after an uncertain COMMIT reply: a successful ROLLBACK ends any
    // remaining transaction before independent ledger/profile proof is read.
    if(!RRPExec("ROLLBACK"))
    {
        rrpStorageReady = false;
        print("[RRP] Transaction state unknown; premium disabled until RRPInit succeeds.");
        return false;
    }
    rrpTransactionOpen = false;
    rrpTransactionConnection = 0;
    return true;
}

stock RRPInit()
{
    rrpStorageReady = false;
    for(new p; p < MAX_PLAYERS; p++) rrpLoaded[p] = false;
    if(connects <= 0 || !RRPBarrier() || !RRPScalar("SELECT @@autocommit AS n", 1)) return 0;
    new query[900];
    format(query, sizeof(query), "SELECT %s FROM rrp_premium LIMIT 0", rrpSelectColumns);
    if(!RRPExec(query)) return print("[RRP] Profile schema missing/incompatible; apply sql/010_premium.sql offline."), 0;
    if(!RRPExec("SELECT op_key,account_id,actor_id,kind,amount,wallet_before,wallet_after,revision_before,revision_after,profile_state,reason,created_at FROM rrp_premium_ledger LIMIT 0"))
        return print("[RRP] Ledger schema missing/incompatible; premium disabled."), 0;
    // Reject look-alike schemas (e.g. text wallets, nullable revisions, missing
    // numeric widths), not just missing tables. The offline schema is explicit.
    if(!RRPScalar("SELECT COUNT(*) AS n FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='rrp_premium' AND IS_NULLABLE='NO' AND COLUMN_TYPE LIKE '%unsigned%' AND ((COLUMN_NAME IN ('vip','active_title','active_color','season_pass') AND DATA_TYPE='tinyint') OR (COLUMN_NAME NOT IN ('vip','active_title','active_color','season_pass') AND DATA_TYPE='int'))", _:E_RRP_PROFILE))
        return print("[RRP] Profile column-type contract failed; premium disabled."), 0;
    if(!RRPScalar("SELECT COUNT(*) AS n FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='rrp_premium_ledger' AND IS_NULLABLE='NO' AND DATA_TYPE='int' AND COLUMN_TYPE LIKE '%unsigned%' AND COLUMN_NAME IN ('account_id','actor_id','wallet_before','wallet_after','revision_before','revision_after','created_at')", 7)
        || !RRPScalar("SELECT COUNT(*) AS n FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='rrp_premium_ledger' AND IS_NULLABLE='NO' AND ((COLUMN_NAME='kind' AND DATA_TYPE='tinyint' AND COLUMN_TYPE LIKE '%unsigned%') OR (COLUMN_NAME='amount' AND DATA_TYPE='int' AND COLUMN_TYPE NOT LIKE '%unsigned%') OR (COLUMN_NAME='op_key' AND DATA_TYPE='varchar' AND CHARACTER_MAXIMUM_LENGTH=64 AND COLLATION_NAME='ascii_bin') OR (COLUMN_NAME='profile_state' AND DATA_TYPE='varchar' AND CHARACTER_MAXIMUM_LENGTH=350 AND COLLATION_NAME='ascii_bin') OR (COLUMN_NAME='reason' AND DATA_TYPE='varchar' AND CHARACTER_MAXIMUM_LENGTH=95))", 5))
        return print("[RRP] Ledger column-type contract failed; premium disabled."), 0;
    if(!RRPScalar("SELECT COUNT(*) AS n FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('rrp_premium','rrp_premium_ledger') AND ENGINE='InnoDB'", 2))
        return print("[RRP] Both premium tables must use InnoDB; premium disabled."), 0;
    if(!RRPScalar("SELECT COUNT(*) AS n FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('rrp_premium','rrp_premium_ledger') AND INDEX_NAME='PRIMARY'", 2)
        || !RRPScalar("SELECT COUNT(*) AS n FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND INDEX_NAME='PRIMARY' AND NON_UNIQUE=0 AND SEQ_IN_INDEX=1 AND ((TABLE_NAME='rrp_premium' AND COLUMN_NAME='account_id') OR (TABLE_NAME='rrp_premium_ledger' AND COLUMN_NAME='op_key'))", 2))
        return print("[RRP] Premium primary-key contract failed; premium disabled."), 0;
    rrpStorageReady = true;
    print("[RRP] Ready: separate R-Coins profile/ledger; RCON credit only; no runtime DDL.");
    return 1;
}

stock bool:RRPReadProfile(account, output[E_RRP_PROFILE], &exists, bool:locked = false)
{
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) output[i] = 0;
    output[rpAccount] = account;
    exists = 0;
    if(account <= 0) return false;
    new query[900];
    if(locked)
        format(query, sizeof(query), "SELECT %s FROM rrp_premium WHERE account_id=%d AND CONNECTION_ID()=%d AND @rrp_tx_guard=%d LIMIT 1 FOR UPDATE", rrpSelectColumns, account, rrpTransactionConnection, rrpTransactionToken);
    else format(query, sizeof(query), "SELECT %s FROM rrp_premium WHERE account_id=%d LIMIT 1", rrpSelectColumns, account);
    new Cache:result = mysql_query(connects, query, true);
    new bool:ok = !mysql_errno(connects) && cache_is_valid(result, connects);
    if(ok)
    {
        new count = cache_get_row_count(connects);
        if(count == 1)
        {
            for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) output[i] = cache_get_field_content_int(0, rrpColumns[i], connects);
            exists = 1;
            ok = output[rpAccount] == account && RRPValid(output);
        }
        else if(count != 0) ok = false;
    }
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    return ok;
}

stock bool:RRPAdopt(playerid, account, session, const profile[E_RRP_PROFILE])
{
    if(!RRPIdentity(playerid, account, session) || !RRPValid(profile)) return false;
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) rrpProfile[playerid][i] = profile[i];
    rrpLoaded[playerid] = true;
    rrpUncertain[playerid] = false;
    rrpBusy[playerid] = false;
    return true;
}

stock RRPLoad(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS || !rrpStorageReady || rrpTransactionOpen || rrpBusy[playerid]) return 0;
    new account = PlayerInfo[playerid][pID], session = rrpSession[playerid];
    if(!RRPIdentity(playerid, account, session)) return 0;
    rrpLoaded[playerid] = false;
    rrpUncertain[playerid] = true;
    new profile[E_RRP_PROFILE], exists;
    if(!RRPReadProfile(account, profile, exists)) return 0;
    // No row is not an error: a new account has a zero profile. Its row is only
    // created inside the first durable premium mutation, never by login DDL.
    return RRPAdopt(playerid, account, session, profile);
}

stock bool:RRPProfileSame(const left[E_RRP_PROFILE], const right[E_RRP_PROFILE])
{
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) if(left[i] != right[i]) return false;
    return true;
}

stock RRPStateText(const profile[E_RRP_PROFILE], output[], size = sizeof(output))
{
    output[0] = EOS;
    new part[16];
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++)
    {
        format(part, sizeof(part), "%d:", profile[i]);
        strcat(output, part, size);
    }
    return 1;
}

// A marker is established BEFORE START, then bound to its physical session.
// Autoreconnect resets user variables, so even a reused CONNECTION_ID cannot
// satisfy the marker in the actual DML. Never recreate the marker after START.
stock bool:RRPBegin()
{
    if(!rrpStorageReady || rrpTransactionOpen) return false;
    rrpTransactionOpen = true;
    rrpTransactionConnection = 0;
    rrpTransactionToken = (rrpTransactionToken % RRP_COUNTER_MAX) + 1;
    new query[180];
    format(query, sizeof(query), "SET @rrp_tx_guard=%d", rrpTransactionToken);
    if(!RRPExec(query)) {RRPBarrier(); return false;}
    format(query, sizeof(query), "SELECT IF(@rrp_tx_guard=%d,CONNECTION_ID(),0) AS n", rrpTransactionToken);
    new Cache:result = mysql_query(connects, query, true);
    new bool:ok = !mysql_errno(connects) && cache_is_valid(result, connects);
    if(ok && cache_get_row_count(connects) == 1) rrpTransactionConnection = cache_get_field_content_int(0, "n", connects);
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    if(!ok || rrpTransactionConnection <= 0 || !RRPExec("START TRANSACTION")
        || !RRPScalar(query, rrpTransactionConnection))
    {RRPBarrier(); return false;}
    return true;
}

stock bool:RRPEnsureRow(account)
{
    if(!rrpTransactionOpen || rrpTransactionConnection <= 0) return false;
    new query[260];
    format(query, sizeof(query), "INSERT INTO rrp_premium(account_id) SELECT %d WHERE CONNECTION_ID()=%d AND @rrp_tx_guard=%d ON DUPLICATE KEY UPDATE account_id=account_id", account, rrpTransactionConnection, rrpTransactionToken);
    return RRPExec(query);
}

stock bool:RRPWriteProfile(const prior[E_RRP_PROFILE], const next[E_RRP_PROFILE])
{
    if(!rrpTransactionOpen || rrpTransactionConnection <= 0) return false;
    new query[2000] = "UPDATE rrp_premium SET ", part[180];
    for(new E_RRP_PROFILE:i = rpWallet; i < E_RRP_PROFILE; i++)
    {
        format(part, sizeof(part), "%s`%s`=%d", i == rpWallet ? ("") : (","), rrpColumns[i], next[i]);
        strcat(query, part);
    }
    format(part, sizeof(part), " WHERE account_id=%d AND revision=%d AND CONNECTION_ID()=%d AND @rrp_tx_guard=%d", prior[rpAccount], prior[rpRevision], rrpTransactionConnection, rrpTransactionToken);
    strcat(query, part);
    return RRPExec(query, true);
}

stock bool:RRPWriteLedger(const op_key[], actor, kind, const prior[E_RRP_PROFILE], const next[E_RRP_PROFILE], const reason[])
{
    if(!rrpTransactionOpen || rrpTransactionConnection <= 0) return false;
    new query[1600], snapshot[350];
    RRPStateText(next, snapshot);
    mysql_format(connects, query, sizeof(query), "INSERT INTO rrp_premium_ledger(op_key,account_id,actor_id,kind,amount,wallet_before,wallet_after,revision_before,revision_after,profile_state,reason,created_at) SELECT '%e',%d,%d,%d,%d,%d,%d,%d,%d,'%e','%e',%d WHERE CONNECTION_ID()=%d AND @rrp_tx_guard=%d",
        op_key, prior[rpAccount], actor, kind, next[rpWallet]-prior[rpWallet], prior[rpWallet], next[rpWallet], prior[rpRevision], next[rpRevision], snapshot, reason, gettime(), rrpTransactionConnection, rrpTransactionToken);
    return RRPExec(query, true);
}

stock bool:RRPProof(const op_key[], actor, kind, const prior[E_RRP_PROFILE], const next[E_RRP_PROFILE], const reason[])
{
    new query[500], snapshot[350], actualState[350], actualReason[96];
    RRPStateText(next, snapshot);
    mysql_format(connects, query, sizeof(query), "SELECT account_id,actor_id,kind,amount,wallet_before,wallet_after,revision_before,revision_after,profile_state,reason FROM rrp_premium_ledger WHERE op_key='%e' LIMIT 1", op_key);
    new Cache:result = mysql_query(connects, query, true);
    new bool:ok = !mysql_errno(connects) && cache_is_valid(result, connects);
    if(ok) ok = cache_get_row_count(connects) == 1;
    if(ok)
    {
        cache_get_field_content(0, "profile_state", actualState, connects, sizeof(actualState));
        cache_get_field_content(0, "reason", actualReason, connects, sizeof(actualReason));
        ok = cache_get_field_content_int(0, "account_id", connects) == prior[rpAccount]
            && cache_get_field_content_int(0, "actor_id", connects) == actor
            && cache_get_field_content_int(0, "kind", connects) == kind
            && cache_get_field_content_int(0, "amount", connects) == next[rpWallet]-prior[rpWallet]
            && cache_get_field_content_int(0, "wallet_before", connects) == prior[rpWallet]
            && cache_get_field_content_int(0, "wallet_after", connects) == next[rpWallet]
            && cache_get_field_content_int(0, "revision_before", connects) == prior[rpRevision]
            && cache_get_field_content_int(0, "revision_after", connects) == next[rpRevision]
            && !strcmp(snapshot, actualState) && !strcmp(reason, actualReason);
    }
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    return ok;
}

stock RRPReloadAfter(playerid, account, session)
{
    if(!RRPIdentity(playerid, account, session)) return 0;
    rrpBusy[playerid] = false;
    rrpLoaded[playerid] = false;
    rrpUncertain[playerid] = true;
    if(rrpStorageReady && !rrpTransactionOpen) return RRPLoad(playerid);
    return 0;
}

stock bool:RRPResolve(playerid, account, session, const op_key[], actor, kind, const prior[E_RRP_PROFILE], const next[E_RRP_PROFILE], const reason[])
{
    new actual[E_RRP_PROFILE], exists;
    if(!rrpTransactionOpen && rrpStorageReady && RRPProof(op_key, actor, kind, prior, next, reason)
        && RRPReadProfile(account, actual, exists) && exists && actual[rpRevision] >= next[rpRevision]
        && (actual[rpRevision] != next[rpRevision] || RRPProfileSame(actual, next)))
        return RRPAdopt(playerid, account, session, actual);
    RRPReloadAfter(playerid, account, session);
    return false;
}

stock bool:RRPCommit(playerid, const desired[E_RRP_PROFILE], const reason[])
{
    if(!RRPReady(playerid) || rrpTransactionOpen || !RRPValid(desired) || strlen(reason) < 1 || strlen(reason) > 95) return false;
    new account = rrpProfile[playerid][rpAccount], session = rrpSession[playerid];
    if(desired[rpAccount] != account || desired[rpRevision] != rrpProfile[playerid][rpRevision]
        || desired[rpRevision] >= RRP_REV_MAX || RRPProfileSame(desired, rrpProfile[playerid])) return false;
    new prior[E_RRP_PROFILE], next[E_RRP_PROFILE], locked[E_RRP_PROFILE], exists, op_key[64];
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) {prior[i] = rrpProfile[playerid][i]; next[i] = desired[i];}
    next[rpRevision]++;
    format(op_key, sizeof(op_key), "profile:%d:%d", account, next[rpRevision]);
    rrpBusy[playerid] = true;
    rrpUncertain[playerid] = true;
    if(!RRPBegin()) {RRPReloadAfter(playerid, account, session); return false;}
    new bool:ok = RRPEnsureRow(account) && RRPReadProfile(account, locked, exists, true)
        && exists && RRPProfileSame(prior, locked)
        && RRPWriteProfile(prior, next) && RRPWriteLedger(op_key, account, 1, prior, next, reason);
    if(ok)
    {
        if(RRPExec("COMMIT")) rrpTransactionOpen = false;
        else RRPBarrier();
    }
    else RRPBarrier();
    return RRPResolve(playerid, account, session, op_key, account, 1, prior, next, reason);
}

// 0 = not found, 1 = matching credit, 2 = receipt reused for different content,
// -1 = database/integrity error. Receipt keys are global, not player-slot keys.
stock RRPFindCredit(const op_key[], account, amount, &revision)
{
    new query[400];
    mysql_format(connects, query, sizeof(query), "SELECT account_id,kind,amount,wallet_before,wallet_after,revision_before,revision_after FROM rrp_premium_ledger WHERE op_key='%e' LIMIT 1", op_key);
    new Cache:result = mysql_query(connects, query, true);
    new status = -1;
    if(!mysql_errno(connects) && cache_is_valid(result, connects))
    {
        new rows = cache_get_row_count(connects);
        if(!rows) status = 0;
        else if(rows == 1)
        {
            if(cache_get_field_content_int(0, "account_id", connects) != account
                || cache_get_field_content_int(0, "kind", connects) != 2
                || cache_get_field_content_int(0, "amount", connects) != amount) status = 2;
            else
            {
                new before = cache_get_field_content_int(0, "wallet_before", connects);
                new after = cache_get_field_content_int(0, "wallet_after", connects);
                new revBefore = cache_get_field_content_int(0, "revision_before", connects);
                revision = cache_get_field_content_int(0, "revision_after", connects);
                if(before >= 0 && before <= RRP_COIN_MAX && after >= 0 && after <= RRP_COIN_MAX
                    && after-before == amount && revBefore >= 0 && revBefore < RRP_REV_MAX && revision == revBefore+1) status = 1;
            }
        }
    }
    if(cache_is_valid(result, connects)) cache_delete(result, connects);
    return status;
}

// Return 1: newly committed; 2: this exact numeric receipt already committed;
// 0: rejected/unknown. A different target or amount never reuses a receipt.
stock RRPCredit(playerid, targetid, amount, receipt)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS || !IsPlayerConnected(playerid)
        || !gPlayerLogged[playerid] || PlayerInfo[playerid][pID] <= 0 || !IsPlayerAdmin(playerid)) return 0;
    if(targetid < 0 || targetid >= MAX_PLAYERS || !RRPReady(targetid)
        || amount < 1 || amount > RRP_COIN_MAX || receipt < 1 || receipt > RRP_COUNTER_MAX || rrpTransactionOpen) return 0;
    new account = rrpProfile[targetid][rpAccount], session = rrpSession[targetid];
    new actor = PlayerInfo[playerid][pID], op_key[64], revision, found;
    format(op_key, sizeof(op_key), "credit:%d", receipt);
    found = RRPFindCredit(op_key, account, amount, revision);
    if(found == 1)
    {
        new actual[E_RRP_PROFILE], exists;
        if(RRPReadProfile(account, actual, exists) && exists && actual[rpRevision] >= revision
            && RRPAdopt(targetid, account, session, actual)) return 2;
        rrpLoaded[targetid] = false; rrpUncertain[targetid] = true;
        return 0;
    }
    if(found != 0 || rrpProfile[targetid][rpWallet] > RRP_COIN_MAX-amount || rrpProfile[targetid][rpRevision] >= RRP_REV_MAX) return 0;
    new prior[E_RRP_PROFILE], next[E_RRP_PROFILE], locked[E_RRP_PROFILE], exists;
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) {prior[i] = rrpProfile[targetid][i]; next[i] = prior[i];}
    next[rpWallet] += amount;
    next[rpRevision]++;
    rrpBusy[targetid] = true; rrpUncertain[targetid] = true;
    if(!RRPBegin()) {RRPReloadAfter(targetid, account, session); return 0;}
    new bool:ok = RRPEnsureRow(account) && RRPReadProfile(account, locked, exists, true)
        && exists && RRPProfileSame(prior, locked)
        && RRPWriteProfile(prior, next) && RRPWriteLedger(op_key, actor, 2, prior, next, "manual-rcon-credit");
    if(ok)
    {
        if(RRPExec("COMMIT")) rrpTransactionOpen = false;
        else RRPBarrier();
    }
    else RRPBarrier();
    if(RRPResolve(targetid, account, session, op_key, actor, 2, prior, next, "manual-rcon-credit")) return 1;
    // Another administrator/process can have won the same receipt while we
    // waited for its row lock. Read the global receipt after rollback/reload.
    if(rrpStorageReady && !rrpTransactionOpen && RRPIdentity(targetid, account, session))
    {
        found = RRPFindCredit(op_key, account, amount, revision);
        if(found == 1 && RRPReady(targetid) && rrpProfile[targetid][rpRevision] >= revision) return 2;
    }
    return 0;
}
