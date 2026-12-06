// RUSSIA RP: persistent activity rewards, daily objectives and season pass.
// Inspired by the donor season/journey systems. No random or administrative prizes.
// Every reward and claim flag is committed together through RRPCommit.
#if defined _rrp_premium_activity
    #endinput
#endif
#define _rrp_premium_activity

#define RRP_ACTIVITY_SEASON_TIERS (10)
#define RRP_ACTIVITY_DAILY_TASKS (3)
#define RRP_ACTIVITY_JOURNEY_TASKS (6)
#define RRP_ACTIVITY_LIMIT (1000000000)
#define RRP_ACTIVITY_DLG_SEASON (32150)
#define RRP_ACTIVITY_DLG_TIER (32151)
#define RRP_ACTIVITY_DLG_DAILY (32152)
#define RRP_ACTIVITY_DLG_JOURNEY (32153)

new const rrpActivityThreshold[RRP_ACTIVITY_SEASON_TIERS] =
    {100, 250, 450, 700, 1000, 1400, 1900, 2500, 3200, 4000};
new const rrpActivityFreePrize[RRP_ACTIVITY_SEASON_TIERS] =
    {10, 15, 20, 25, 30, 35, 40, 45, 50, 75};
new const rrpActivityPaidPrize[RRP_ACTIVITY_SEASON_TIERS] =
    {25, 35, 45, 60, 75, 90, 110, 130, 160, 200};
new const rrpActivityDailyPrize[RRP_ACTIVITY_DAILY_TASKS] = {10, 15, 15};
new const rrpActivityDailyXP[RRP_ACTIVITY_DAILY_TASKS] = {100, 150, 150};
new const rrpActivityJourneyPrize[RRP_ACTIVITY_JOURNEY_TASKS] = {10, 15, 20, 20, 15, 20};
new const rrpActivityJourneyName[RRP_ACTIVITY_JOURNEY_TASKS][] =
{
    "Достичь 5 уровня",
    "Устроиться на работу",
    "Стать владельцем дома",
    "Приобрести личный транспорт",
    "Вступить в семью",
    "Провести 60 активных минут в игре"
};

enum E_RRP_ACTIVITY
{
    raAccount,
    raTime,
    Float:raX,
    Float:raY,
    Float:raZ,
    raWorld,
    raInterior,
    raState,
    bool:raValid,
    raChoice,
    raChoiceAccount,
    raChoiceSeason,
    raChoiceDay
};
new rrpActivity[MAX_PLAYERS][E_RRP_ACTIVITY];

// Pure helper shared with the shop: a purchase can normalize its own clone
// and apply the product in the same commit, rather than resetting other rights.
stock bool:RRPCalendarDesired(desired[E_RRP_PROFILE])
{
    new bool:changed = false;
    new season = RRPSeason(), day = RRPToday();
    if(desired[rpSeason] != season)
    {
        desired[rpSeason] = season;
        desired[rpSeasonXP] = 0;
        desired[rpSeasonFree] = 0;
        desired[rpSeasonPaid] = 0;
        desired[rpSeasonPass] = 0;
        changed = true;
    }
    if(desired[rpDailyDay] != day)
    {
        desired[rpDailyDay] = day;
        desired[rpDailyMinutes] = 0;
        desired[rpDailyDrive] = 0;
        desired[rpDailyWalk] = 0;
        desired[rpDailyClaim] = 0;
        changed = true;
    }
    return changed;
}

stock RRPActivityCopy(playerid, desired[E_RRP_PROFILE])
{
    for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) desired[i] = rrpProfile[playerid][i];
    return 1;
}

stock bool:RPPTouchCalendar(playerid)
{
    if(!RRPReady(playerid)) return false;
    new desired[E_RRP_PROFILE];
    RRPActivityCopy(playerid, desired);
    if(!RRPCalendarDesired(desired)) return true;
    return RRPCommit(playerid, desired, "activity_calendar");
}

stock RRPActivityReset(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return 0;
    for(new E_RRP_ACTIVITY:i = E_RRP_ACTIVITY:0; i < E_RRP_ACTIVITY; i++) rrpActivity[playerid][i] = 0;
    rrpActivity[playerid][raChoice] = -1;
    return 1;
}

stock RRPActivityNotice(playerid, const message[])
{
    return SendClientMessage(playerid, 0xF5C96AFF, message);
}

stock bool:RRPActivityCanClaim(playerid)
{
    if(!RRPReady(playerid) || !IsPlayerConnected(playerid) || IsPlayerNPC(playerid)) return false;
    if(gPlayerLogged[playerid] != 1) return false;
    new playerState = GetPlayerState(playerid);
    if(playerState != PLAYER_STATE_ONFOOT && playerState != PLAYER_STATE_DRIVER && playerState != PLAYER_STATE_PASSENGER) return false;
    if(PlayerInfo[playerid][pJailed] > 0 || PlayerInfo[playerid][pJailTime] > 0 || PlayerInfo[playerid][pHospital] > 0) return false;
    return true;
}

stock bool:RRPActivityCanProgress(playerid)
{
    if(!RRPActivityCanClaim(playerid)) return false;
    new playerState = GetPlayerState(playerid);
    if(playerState != PLAYER_STATE_ONFOOT && playerState != PLAYER_STATE_DRIVER) return false;
    if(GetPVarInt(playerid, "AFK_Time") > 2) return false;
    return true;
}

stock RRPActivityIncrease(&value, amount, limit = RRP_ACTIVITY_LIMIT)
{
    if(amount <= 0 || value >= limit) return 0;
    if(value > limit - amount) value = limit;
    else value += amount;
    return 1;
}

stock bool:RRPActivityCredit(desired[E_RRP_PROFILE], coins, xp = 0)
{
    if(coins < 0 || xp < 0 || desired[rpWallet] < 0 || desired[rpWallet] > RRP_ACTIVITY_LIMIT - coins) return false;
    desired[rpWallet] += coins;
    RRPActivityIncrease(desired[rpSeasonXP], xp);
    return true;
}

// Called by the single main-module timer once a minute. The first call only
// establishes a baseline. Failed commits drop this sample rather than retrying
// an uncertain increment; only a proven commit exposes progress or rewards.
stock RRPActivityTick(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return 0;
    if(!RRPReady(playerid)) return RRPActivityReset(playerid);

    new now = gettime(), playerState = GetPlayerState(playerid);
    new world = GetPlayerVirtualWorld(playerid), interior = GetPlayerInterior(playerid);
    new account = rrpProfile[playerid][rpAccount];
    new bool:allowed = RRPActivityCanProgress(playerid);
    new Float:x, Float:y, Float:z;
    GetPlayerPos(playerid, x, y, z);
    if(!(x >= -20000.0 && x <= 20000.0 && y >= -20000.0 && y <= 20000.0 && z >= -20000.0 && z <= 20000.0)) allowed = false;

    new elapsed = now - rrpActivity[playerid][raTime];
    new bool:sample = allowed && rrpActivity[playerid][raValid]
        && rrpActivity[playerid][raAccount] == account
        && elapsed >= 55 && elapsed <= 85
        && rrpActivity[playerid][raWorld] == world
        && rrpActivity[playerid][raInterior] == interior
        && rrpActivity[playerid][raState] == playerState;
    new Float:distance = 0.0;
    if(sample)
    {
        new Float:dx = x - rrpActivity[playerid][raX];
        new Float:dy = y - rrpActivity[playerid][raY];
        new Float:dz = z - rrpActivity[playerid][raZ];
        distance = floatsqroot(dx * dx + dy * dy + dz * dz);
        new Float:minimum = (playerState == PLAYER_STATE_DRIVER) ? 25.0 : 3.0;
        new Float:maximum = float(elapsed) * ((playerState == PLAYER_STATE_DRIVER) ? 80.0 : 8.0);
        if(!(distance >= minimum && distance <= maximum)) sample = false;
    }

    // Always consume the volatile sample, including failures, reconnects,
    // teleports and pauses. A stale position cannot be credited later.
    rrpActivity[playerid][raAccount] = account;
    rrpActivity[playerid][raTime] = now;
    rrpActivity[playerid][raX] = x;
    rrpActivity[playerid][raY] = y;
    rrpActivity[playerid][raZ] = z;
    rrpActivity[playerid][raWorld] = world;
    rrpActivity[playerid][raInterior] = interior;
    rrpActivity[playerid][raState] = playerState;
    rrpActivity[playerid][raValid] = allowed;

    new desired[E_RRP_PROFILE];
    RRPActivityCopy(playerid, desired);
    new bool:changed = RRPCalendarDesired(desired);
    if(sample)
    {
        RRPActivityIncrease(desired[rpDailyMinutes], 1, 1440);
        RRPActivityIncrease(desired[rpTotalMinutes], 1);
        RRPActivityIncrease(desired[rpSeasonXP], 10);
        new metres = floatround(distance, floatround_floor);
        if(playerState == PLAYER_STATE_DRIVER) RRPActivityIncrease(desired[rpDailyDrive], metres, 1000000);
        else RRPActivityIncrease(desired[rpDailyWalk], metres, 1000000);
        changed = true;
    }
    if(changed) return RRPCommit(playerid, desired, "activity_minute");
    return 1;
}

stock RRPActivityStatus(claimed, ready, output[], size)
{
    if(claimed) format(output, size, "Получено");
    else if(ready) format(output, size, "Забрать");
    else format(output, size, "В процессе");
    return 1;
}

stock RRPActivityContext(playerid)
{
    rrpActivity[playerid][raChoiceAccount] = rrpProfile[playerid][rpAccount];
    rrpActivity[playerid][raChoiceSeason] = rrpProfile[playerid][rpSeason];
    rrpActivity[playerid][raChoiceDay] = rrpProfile[playerid][rpDailyDay];
    rrpActivity[playerid][raChoice] = -1;
    return 1;
}

stock RRPShowSeason(playerid)
{
    if(!RPPTouchCalendar(playerid)) return RRPActivityNotice(playerid, "Профиль пока недоступен. Повторите позже.");
    RRPActivityContext(playerid);
    new body[2200], line[200], freeStatus[20], paidStatus[20], caption[100];
    format(body, sizeof(body), "Уровень / XP\tБесплатная награда\tС пропуском\tГотовность\n");
    for(new tier = 0; tier < RRP_ACTIVITY_SEASON_TIERS; tier++)
    {
        new bit = 1 << tier;
        new ready = rrpProfile[playerid][rpSeasonXP] >= rrpActivityThreshold[tier];
        RRPActivityStatus(rrpProfile[playerid][rpSeasonFree] & bit, ready, freeStatus, sizeof(freeStatus));
        if(!rrpProfile[playerid][rpSeasonPass]) format(paidStatus, sizeof(paidStatus), "Нужен пропуск");
        else RRPActivityStatus(rrpProfile[playerid][rpSeasonPaid] & bit, ready, paidStatus, sizeof(paidStatus));
        format(line, sizeof(line), "%d / %d XP\t%d R-Coins: %s\t%d R-Coins: %s\t%s\n",
            tier + 1, rrpActivityThreshold[tier], rrpActivityFreePrize[tier], freeStatus,
            rrpActivityPaidPrize[tier], paidStatus, ready ? ("Доступен") : ("Нужен XP"));
        strcat(body, line, sizeof(body));
    }
    format(caption, sizeof(caption), "Сезонный пропуск | %d XP | %s", rrpProfile[playerid][rpSeasonXP],
        rrpProfile[playerid][rpSeasonPass] ? ("Премиум") : ("Бесплатный"));
    return ShowPlayerDialog(playerid, RRP_ACTIVITY_DLG_SEASON, DIALOG_STYLE_TABLIST_HEADERS,
        caption, body, "Открыть", "Закрыть");
}

stock RRPShowSeasonTier(playerid, tier)
{
    if(tier < 0 || tier >= RRP_ACTIVITY_SEASON_TIERS || !RPPTouchCalendar(playerid)) return 0;
    RRPActivityContext(playerid);
    rrpActivity[playerid][raChoice] = tier;
    new body[1000], caption[80];
    format(caption, sizeof(caption), "Сезон: награда за %d уровень", tier + 1);
    format(body, sizeof(body), "{FFFFFF}Необходимо: %d XP. Ваш прогресс: %d XP.\n\n\
Бесплатная награда: {F5C96A}%d R-Coins{FFFFFF}.\n\
Дополнительно с премиум-пропуском: {F5C96A}%d R-Coins{FFFFFF}.\n\n\
Каждая дорожка выдаётся один раз за сезон. Полученные бесплатные\n\
награды не мешают забрать премиум после покупки пропуска.\n\n\
XP: 10 за активную минуту, ещё 100/150/150 за дневные задачи.\n\
Пауза, тюрьма, лечение и наблюдение прогресс не дают.\n\
Пропуск действует в текущем 30-дневном сезоне.",
        rrpActivityThreshold[tier], rrpProfile[playerid][rpSeasonXP],
        rrpActivityFreePrize[tier], rrpActivityPaidPrize[tier]);
    return ShowPlayerDialog(playerid, RRP_ACTIVITY_DLG_TIER, DIALOG_STYLE_MSGBOX,
        caption, body, "Забрать", "Назад");
}

stock bool:RRPActivityDailyReady(playerid, task)
{
    switch(task)
    {
        case 0: return rrpProfile[playerid][rpDailyMinutes] >= 15;
        case 1: return rrpProfile[playerid][rpDailyDrive] >= 2000;
        case 2: return rrpProfile[playerid][rpDailyWalk] >= 750;
    }
    return false;
}

stock RRPShowDaily(playerid)
{
    if(!RPPTouchCalendar(playerid)) return RRPActivityNotice(playerid, "Профиль пока недоступен. Повторите позже.");
    RRPActivityContext(playerid);
    new body[1200], line[260], status[20];
    format(body, sizeof(body), "Задача\tПрогресс\tНаграда\tСтатус\n");
    for(new task = 0; task < RRP_ACTIVITY_DAILY_TASKS; task++)
    {
        RRPActivityStatus(rrpProfile[playerid][rpDailyClaim] & (1 << task), RRPActivityDailyReady(playerid, task), status, sizeof(status));
        switch(task)
        {
            case 0: format(line, sizeof(line), "15 активных минут\t%d / 15 мин\t10 R-Coins + 100 XP\t%s\n", min(rrpProfile[playerid][rpDailyMinutes], 15), status);
            case 1: format(line, sizeof(line), "За рулём: 2 километра\t%d / 2000 м\t15 R-Coins + 150 XP\t%s\n", min(rrpProfile[playerid][rpDailyDrive], 2000), status);
            case 2: format(line, sizeof(line), "Пешая прогулка: 750 метров\t%d / 750 м\t15 R-Coins + 150 XP\t%s\n", min(rrpProfile[playerid][rpDailyWalk], 750), status);
        }
        strcat(body, line, sizeof(body));
    }
    return ShowPlayerDialog(playerid, RRP_ACTIVITY_DLG_DAILY, DIALOG_STYLE_TABLIST_HEADERS,
        "Дневные задачи | обновление в 00:00 МСК", body, "Забрать", "Закрыть");
}

stock bool:RRPActivityJourneyReady(playerid, task)
{
    switch(task)
    {
        case 0: return PlayerInfo[playerid][pLevel] >= 5;
        case 1: return PlayerInfo[playerid][pJob] > 0;
        case 2:
        {
            new house = PlayerInfo[playerid][pPhousekey];
            if(house < 0 || house >= sizeof(HouseInfo) || house == 255) return false;
            return HouseInfo[house][hOwned] == 1 && !strcmp(HouseInfo[house][hOwner], PlayerInfo[playerid][pNames], true);
        }
        case 3:
        {
            return (PlayerInfo[playerid][pCar] >= 400 && PlayerInfo[playerid][pCar] <= 611)
                || (PlayerInfo[playerid][pCar2] >= 400 && PlayerInfo[playerid][pCar2] <= 611)
                || (PlayerInfo[playerid][pCar3] >= 400 && PlayerInfo[playerid][pCar3] <= 611)
                || rrpProfile[playerid][rpGarage] != 0;
        }
        case 4: return PlayerInfo[playerid][pFamily] > 0;
        case 5: return rrpProfile[playerid][rpTotalMinutes] >= 60;
    }
    return false;
}

stock RRPShowJourney(playerid)
{
    if(!RPPTouchCalendar(playerid)) return RRPActivityNotice(playerid, "Профиль пока недоступен. Повторите позже.");
    RRPActivityContext(playerid);
    new body[1500], line[220], status[20];
    format(body, sizeof(body), "Достижение\tНаграда\tСтатус\n");
    for(new task = 0; task < RRP_ACTIVITY_JOURNEY_TASKS; task++)
    {
        RRPActivityStatus(rrpProfile[playerid][rpQuests] & (1 << task), RRPActivityJourneyReady(playerid, task), status, sizeof(status));
        format(line, sizeof(line), "%s\t%d R-Coins\t%s\n", rrpActivityJourneyName[task], rrpActivityJourneyPrize[task], status);
        strcat(body, line, sizeof(body));
    }
    return ShowPlayerDialog(playerid, RRP_ACTIVITY_DLG_JOURNEY, DIALOG_STYLE_TABLIST_HEADERS,
        "Первые достижения | награды навсегда", body, "Забрать", "Закрыть");
}

stock RRPActivityClaimTier(playerid, tier)
{
    if(tier < 0 || tier >= RRP_ACTIVITY_SEASON_TIERS) return 0;
    if(rrpProfile[playerid][rpSeasonXP] < rrpActivityThreshold[tier]) return RRPActivityNotice(playerid, "Для этой награды пока не хватает сезонного XP.");
    new bit = 1 << tier, coins = 0;
    new desired[E_RRP_PROFILE];
    RRPActivityCopy(playerid, desired);
    if(!(desired[rpSeasonFree] & bit))
    {
        coins += rrpActivityFreePrize[tier];
        desired[rpSeasonFree] |= bit;
    }
    if(desired[rpSeasonPass] && !(desired[rpSeasonPaid] & bit))
    {
        coins += rrpActivityPaidPrize[tier];
        desired[rpSeasonPaid] |= bit;
    }
    if(!coins) return RRPActivityNotice(playerid, "Доступные награды уже получены. Премиум-дорожка требует пропуска.");
    if(!RRPActivityCredit(desired, coins)) return RRPActivityNotice(playerid, "В кошельке нет места для награды. Сначала потратьте часть R-Coins.");
    if(!RRPCommit(playerid, desired, "season_reward")) return RRPActivityNotice(playerid, "Награда пока не подтверждена. Повторите после загрузки профиля.");
    new message[140];
    format(message, sizeof(message), "Сезонный уровень %d: получено %d R-Coins.", tier + 1, coins);
    RRPActivityNotice(playerid, message);
    return RRPShowSeason(playerid);
}

stock RRPActivityClaimDaily(playerid, task)
{
    if(task < 0 || task >= RRP_ACTIVITY_DAILY_TASKS) return 0;
    new bit = 1 << task;
    if(rrpProfile[playerid][rpDailyClaim] & bit) return RRPActivityNotice(playerid, "Эта дневная награда уже получена.");
    if(!RRPActivityDailyReady(playerid, task)) return RRPActivityNotice(playerid, "Задача ещё не выполнена. Двигайтесь в игре; пауза прогресс не даёт.");
    new desired[E_RRP_PROFILE];
    RRPActivityCopy(playerid, desired);
    if(!RRPActivityCredit(desired, rrpActivityDailyPrize[task], rrpActivityDailyXP[task])) return RRPActivityNotice(playerid, "В кошельке нет места для награды. Сначала потратьте часть R-Coins.");
    desired[rpDailyClaim] |= bit;
    if(!RRPCommit(playerid, desired, "daily_reward")) return RRPActivityNotice(playerid, "Награда пока не подтверждена. Повторите после загрузки профиля.");
    new message[140];
    format(message, sizeof(message), "Дневная задача: получено %d R-Coins и %d сезонного XP.", rrpActivityDailyPrize[task], rrpActivityDailyXP[task]);
    RRPActivityNotice(playerid, message);
    return RRPShowDaily(playerid);
}

stock RRPActivityClaimJourney(playerid, task)
{
    if(task < 0 || task >= RRP_ACTIVITY_JOURNEY_TASKS) return 0;
    new bit = 1 << task;
    if(rrpProfile[playerid][rpQuests] & bit) return RRPActivityNotice(playerid, "Эта награда за достижение уже получена.");
    if(!RRPActivityJourneyReady(playerid, task)) return RRPActivityNotice(playerid, "Сначала выполните условие достижения.");
    new desired[E_RRP_PROFILE];
    RRPActivityCopy(playerid, desired);
    if(!RRPActivityCredit(desired, rrpActivityJourneyPrize[task])) return RRPActivityNotice(playerid, "В кошельке нет места для награды. Сначала потратьте часть R-Coins.");
    desired[rpQuests] |= bit;
    if(!RRPCommit(playerid, desired, "journey_reward")) return RRPActivityNotice(playerid, "Награда пока не подтверждена. Повторите после загрузки профиля.");
    new message[140];
    format(message, sizeof(message), "Достижение выполнено: получено %d R-Coins.", rrpActivityJourneyPrize[task]);
    RRPActivityNotice(playerid, message);
    return RRPShowJourney(playerid);
}

stock bool:RRPActivityDialog(playerid, dialogid, response, listitem, inputtext[])
{
    #pragma unused inputtext
    if(dialogid != RRP_ACTIVITY_DLG_SEASON && dialogid != RRP_ACTIVITY_DLG_TIER
        && dialogid != RRP_ACTIVITY_DLG_DAILY && dialogid != RRP_ACTIVITY_DLG_JOURNEY) return false;
    if(!RRPReady(playerid))
    {
        RRPActivityNotice(playerid, "Профиль пока недоступен. Повторите позже.");
        return true;
    }
    if(!response)
    {
        if(dialogid == RRP_ACTIVITY_DLG_TIER) RRPShowSeason(playerid);
        return true;
    }
    if(!RRPActivityCanClaim(playerid))
    {
        RRPActivityNotice(playerid, "Награды можно получить после появления в игре, вне тюрьмы и лечения.");
        return true;
    }
    if(rrpActivity[playerid][raChoiceAccount] != rrpProfile[playerid][rpAccount]) return true;
    if(!RPPTouchCalendar(playerid))
    {
        RRPActivityNotice(playerid, "Профиль пока недоступен. Повторите позже.");
        return true;
    }
    switch(dialogid)
    {
        case RRP_ACTIVITY_DLG_SEASON:
        {
            if(listitem >= 0 && listitem < RRP_ACTIVITY_SEASON_TIERS) RRPShowSeasonTier(playerid, listitem);
        }
        case RRP_ACTIVITY_DLG_TIER:
        {
            new tier = rrpActivity[playerid][raChoice];
            rrpActivity[playerid][raChoice] = -1;
            if(rrpActivity[playerid][raChoiceSeason] != RRPSeason()) RRPShowSeason(playerid);
            else RRPActivityClaimTier(playerid, tier);
        }
        case RRP_ACTIVITY_DLG_DAILY:
        {
            if(rrpActivity[playerid][raChoiceDay] != RRPToday()) RRPShowDaily(playerid);
            else RRPActivityClaimDaily(playerid, listitem);
        }
        case RRP_ACTIVITY_DLG_JOURNEY: RRPActivityClaimJourney(playerid, listitem);
    }
    return true;
}
