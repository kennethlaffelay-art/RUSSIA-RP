// Offline fixture: the production include is compiled unchanged below.
#include <core>
#include <string>
#include <a_mysql>
#define MAX_PLAYERS 4
#define EOS 0
enum E_TEST_PLAYER {pID, pCash, pDonatemoney2, pDonateadm, pRealdonate};
new PlayerInfo[MAX_PLAYERS][E_TEST_PLAYER];
new bool:gPlayerLogged[MAX_PLAYERS];
new connects = 1;
native format(output[], size, const pattern[], {Float,_}:...);
native bool:IsPlayerConnected(playerid);
native bool:IsPlayerAdmin(playerid);
native gettime();
native TestPlayer(playerid, connected, rcon);
native TestCase(const label[]);
native Check(bool:condition, const label[]);
native TestSQL(const query[]);
native TestScalar(const query[], expected, const label[]);
native TestFault(mode);
native TestQueryCount();
native TestFailures();
#include "../gamemodes/rrp/premium_core.inc"

stock Fixture()
{
    TestFault(0);
    TestSQL("ROLLBACK");
    TestSQL("DELETE FROM rrp_premium_ledger");
    TestSQL("DELETE FROM rrp_premium");
    for(new p; p < MAX_PLAYERS; p++)
    {
        RRPReset(p);
        PlayerInfo[p][pID] = p == 0 ? 9001 : (p == 1 ? 77 : (p == 2 ? 88 : 99));
        PlayerInfo[p][pCash] = 100000+p;
        PlayerInfo[p][pDonatemoney2] = 2500+p;
        PlayerInfo[p][pDonateadm] = 300+p;
        PlayerInfo[p][pRealdonate] = 400+p;
        gPlayerLogged[p] = true;
        TestPlayer(p, 1, p == 0);
    }
    Check(RRPInit() == 1, "fixture schema accepted");
    Check(RRPLoad(1) == 1 && RRPReady(1), "fixture lazy profile loaded");
    return 1;
}
stock CopyDesired(output[E_RRP_PROFILE])
{
    for(new E_RRP_PROFILE:i; i < E_RRP_PROFILE; i++) output[i] = rrpProfile[1][i];
    return 1;
}
stock PreserveLegacy()
{
    for(new p; p < MAX_PLAYERS; p++)
        Check(PlayerInfo[p][pCash] == 100000+p && PlayerInfo[p][pDonatemoney2] == 2500+p
            && PlayerInfo[p][pDonateadm] == 300+p && PlayerInfo[p][pRealdonate] == 400+p,
            "all legacy RAM wallets preserved");
    TestScalar("SELECT SUM(cash+donatemoney2+donateadm+realdonate) FROM accounts", 206400,
        "legacy SQL wallets preserved");
    return 1;
}
main()
{
    new desired[E_RRP_PROFILE], profile[E_RRP_PROFILE], before;

    TestCase("actual-validator-boundaries");
    profile[rpAccount] = 77;
    Check(RRPValid(profile), "zero valid profile");
    profile[rpWallet] = RRP_COIN_MAX;
    profile[rpTitles] = RRP_MASK_MAX;
    profile[rpColors] = RRP_MASK_MAX;
    profile[rpQuests] = RRP_MASK_MAX;
    Check(RRPValid(profile), "full 30-bit masks and maximum wallet accepted");
    profile[rpWallet]++;
    Check(!RRPValid(profile), "wallet above cap rejected");
    profile[rpWallet] = 0;
    profile[rpTitles]++;
    Check(!RRPValid(profile), "31st ownership bit rejected");
    profile[rpTitles] = 0;
    profile[rpDailyMinutes] = RRP_COUNTER_MAX+1;
    Check(!RRPValid(profile), "counter cap enforced separately from masks");
    profile[rpDailyMinutes] = 0;
    profile[rpVip] = 4;
    Check(!RRPValid(profile), "invalid VIP rejected");
    profile[rpVip] = 0;
    profile[rpAccount] = -1;
    Check(!RRPValid(profile), "negative account rejected");

    TestCase("load-is-read-only-and-session-identity");
    Fixture();
    TestScalar("SELECT COUNT(*) FROM rrp_premium", 0, "login does not insert profile");
    Check(!RRPReady(-1) && !RRPReady(MAX_PLAYERS), "invalid slots safe");
    new session;
    while(session < 1000 && !RRPIdentity(1, 77, session)) session++;
    Check(session < 1000, "current session identity discoverable through public guard");
    RRPReset(1);
    Check(!RRPIdentity(1, 77, session), "old session invalid after reset");
    Check(RRPLoad(1) == 1, "new session loads");
    TestPlayer(1, 0, 0);
    Check(!RRPReady(1), "disconnected slot rejected");
    TestPlayer(1, 1, 0);
    PreserveLegacy();

    TestCase("RCON-credit-authorization-and-global-receipt-replay");
    Fixture();
    before = TestQueryCount();
    Check(RRPCredit(2, 1, 1000, 1001) == 0, "non-RCON credit refused");
    Check(TestQueryCount() == before, "unauthorized credit makes no SQL call");
    Check(RRPCredit(0, 1, 1000, 1001) == 1, "new RCON credit committed");
    Check(rrpProfile[1][rpWallet] == 1000 && rrpProfile[1][rpRevision] == 1, "credit RAM canonical");
    TestScalar("SELECT coins FROM rrp_premium WHERE account_id=77", 1000, "credit durable");
    Check(RRPCredit(0, 1, 1000, 1001) == 2, "exact receipt replay idempotent");
    Check(RRPCredit(0, 1, 999, 1001) == 0, "receipt reused with changed amount rejected");
    Check(RRPLoad(2) == 1, "second account loaded");
    Check(RRPCredit(0, 2, 1000, 1001) == 0, "receipt reused with changed target rejected");
    TestScalar("SELECT COUNT(*) FROM rrp_premium_ledger", 1, "one credit receipt total");
    TestScalar("SELECT COUNT(*) FROM rrp_premium WHERE account_id=88", 0, "wrong-target receipt creates no row");
    RRPReset(1); Check(RRPLoad(1) == 1, "reconnect profile reload");
    Check(RRPCredit(0, 1, 1000, 1001) == 2, "receipt survives reconnect");
    PreserveLegacy();

    TestCase("actual-purchase-and-stale-revision");
    Fixture();
    Check(RRPCredit(0, 1, 1000, 1101) == 1, "purchase seed credit");
    CopyDesired(desired); desired[rpWallet] -= 350; desired[rpVip] = 1;
    Check(RRPCommit(1, desired, "vip-purchase"), "purchase committed");
    Check(rrpProfile[1][rpWallet] == 650 && rrpProfile[1][rpVip] == 1, "purchase rights and wallet together");
    Check(!RRPCommit(1, desired, "vip-purchase"), "old desired revision cannot replay");
    CopyDesired(desired); desired[rpWallet]--;
    TestSQL("UPDATE rrp_premium SET coins=coins+20,revision=revision+1 WHERE account_id=77");
    Check(!RRPCommit(1, desired, "stale-purchase"), "concurrent canonical revision wins");
    Check(rrpProfile[1][rpWallet] == 670 && rrpProfile[1][rpRevision] == 3 && RRPReady(1), "stale failure reloads canonical profile");
    TestScalar("SELECT COUNT(*) FROM rrp_premium_ledger", 2, "stale purchase creates no receipt");
    PreserveLegacy();

    new failures[] = {1, 2, 4, 5, 7, 9, 10, 11};
    for(new i; i < sizeof(failures); i++)
    {
        new label[80]; format(label, sizeof(label), "failure-atomicity-mode-%d", failures[i]); TestCase(label);
        Fixture();
        Check(RRPCredit(0, 1, 1000, 1200+i) == 1, "fault seed credit");
        CopyDesired(desired); desired[rpWallet] -= 100; desired[rpVip] = 2;
        TestFault(failures[i]);
        Check(!RRPCommit(1, desired, "fault-purchase"), "failed or reconnected transaction rejected");
        TestScalar("SELECT coins FROM rrp_premium WHERE account_id=77", 1000, "failure preserves durable wallet");
        TestScalar("SELECT revision FROM rrp_premium WHERE account_id=77", 1, "failure preserves revision");
        TestScalar("SELECT COUNT(*) FROM rrp_premium_ledger", 1, "failure leaves no orphan receipt");
        Check(rrpProfile[1][rpWallet] == 1000 && rrpProfile[1][rpVip] == 0 && RRPReady(1), "failure reload preserves rights and ready state");
        PreserveLegacy();
    }

    TestCase("commit-reply-lost-after-durable-success");
    Fixture(); Check(RRPCredit(0, 1, 1000, 1301) == 1, "lost reply seed");
    CopyDesired(desired); desired[rpWallet] -= 100; desired[rpVip] = 1;
    TestFault(3);
    Check(RRPCommit(1, desired, "lost-commit-reply"), "independent ledger proof recovers committed result");
    Check(rrpProfile[1][rpWallet] == 900 && rrpProfile[1][rpVip] == 1 && RRPReady(1), "lost reply adopts durable state");
    Check(!RRPCommit(1, desired, "lost-commit-reply"), "lost reply retry cannot double charge");
    TestScalar("SELECT COUNT(*) FROM rrp_premium_ledger", 2, "one purchase receipt after lost reply");
    PreserveLegacy();

    TestCase("unknown-rollback-disables-until-reinit");
    Fixture(); Check(RRPCredit(0, 1, 1000, 1401) == 1, "unknown rollback seed");
    CopyDesired(desired); desired[rpWallet] -= 100; desired[rpVip] = 1;
    TestFault(6);
    Check(!RRPCommit(1, desired, "unknown-rollback"), "unknown connection state returns failure");
    Check(!RRPReady(1), "premium fails closed when rollback cannot be proved");
    TestScalar("SELECT coins FROM rrp_premium WHERE account_id=77", 900, "committed truth survives unknown reply");
    Check(RRPInit() == 1 && RRPLoad(1) == 1 && RRPReady(1), "explicit reinit restores known state");
    Check(rrpProfile[1][rpWallet] == 900 && rrpProfile[1][rpVip] == 1, "recovery adopts exact durable purchase");
    PreserveLegacy();

    TestCase("proof-outage-after-real-commit");
    Fixture(); Check(RRPCredit(0, 1, 1000, 1501) == 1, "proof outage seed");
    CopyDesired(desired); desired[rpWallet] -= 100; desired[rpVip] = 1;
    TestFault(8);
    Check(!RRPCommit(1, desired, "proof-unavailable"), "unavailable proof never reports confirmed success");
    TestScalar("SELECT coins FROM rrp_premium WHERE account_id=77", 900, "durable purchase remains real");
    Check(rrpProfile[1][rpWallet] == 900 && rrpProfile[1][rpVip] == 1, "readable canonical profile preserved after proof outage");
    Check(!RRPCommit(1, desired, "proof-unavailable"), "outage retry does not charge again");
    PreserveLegacy();

    TestCase("signed-overflow-and-revision-boundaries");
    Fixture();
    Check(RRPCredit(0, 1, RRP_COIN_MAX-1, 1601) == 1, "large safe credit");
    Check(RRPCredit(0, 1, 2, 1602) == 0, "addition cap checked before addition");
    Check(RRPCredit(0, 1, 1, 1603) == 1, "exact wallet cap accepted");
    before = TestQueryCount();
    Check(RRPCredit(0, 1, cellmax, 1604) == 0 && RRPCredit(0, 1, cellmin, 1605) == 0,
        "signed extreme amounts rejected");
    Check(RRPCredit(0, 1, 1, cellmax) == 0 && RRPCredit(0, 1, 1, 0) == 0,
        "invalid receipt range rejected");
    Check(TestQueryCount() == before, "invalid extremes do not touch SQL");
    TestSQL("UPDATE rrp_premium SET revision=1000000000 WHERE account_id=77");
    Check(RRPLoad(1) == 1, "maximum revision loads");
    CopyDesired(desired); desired[rpWallet]--;
    Check(!RRPCommit(1, desired, "revision-overflow") && RRPCredit(0, 1, 1, 1606) == 0,
        "maximum revision prevents further mutation");
    TestScalar("SELECT coins FROM rrp_premium WHERE account_id=77", RRP_COIN_MAX, "overflow attempts preserve wallet");
    PreserveLegacy();

    TestCase("reason-validation-and-SQL-escaping");
    Fixture(); Check(RRPCredit(0, 1, 1000, 1701) == 1, "escaping seed");
    CopyDesired(desired); desired[rpWallet]--;
    Check(!RRPCommit(1, desired, ""), "empty reason rejected");
    Check(RRPCommit(1, desired, "quote'purchase"), "quote escaped through real client connection");
    TestScalar("SELECT COUNT(*) FROM rrp_premium_ledger WHERE HEX(reason)='71756F7465277075726368617365'", 1,
        "escaped reason persisted without corruption");
    PreserveLegacy();

    TestCase("schema-metadata-engine-and-autocommit-fail-closed");
    Fixture();
    TestSQL("ALTER TABLE rrp_premium ENGINE=MyISAM");
    Check(RRPInit() == 0 && !RRPReady(1), "nontransactional profile engine rejected");
    TestSQL("ALTER TABLE rrp_premium ENGINE=InnoDB");
    TestSQL("ALTER TABLE rrp_premium_ledger MODIFY reason VARCHAR(96) NOT NULL");
    Check(RRPInit() == 0, "wrong ledger reason width rejected");
    TestSQL("ALTER TABLE rrp_premium_ledger MODIFY reason VARCHAR(95) NOT NULL");
    TestSQL("SET autocommit=0");
    Check(RRPInit() == 0, "autocommit-off shared connection rejected");
    TestSQL("SET autocommit=1");
    Check(RRPInit() == 1 && RRPLoad(1) == 1, "correct schema and connection recover");
    PreserveLegacy();
    return TestFailures();
}
