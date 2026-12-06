#!/usr/bin/env python3
"""Run actual premium_activity.inc in the trusted 32-cell Pawn VM, offline.
Game natives/profile commits are deterministic adapters; no server or live DB.
"""
from pathlib import Path
import hashlib, json, re, subprocess
ROOT = Path(__file__).resolve().parents[1]
PAWN = Path('/workspace/tooling/bin/pawncc')
VM = Path('/workspace/tooling/pawn/pawnruns-standard')
core = ROOT / 'gamemodes/rrp/premium_core.inc'
module = ROOT / 'gamemodes/rrp/premium_activity.inc'
enum = re.search(r'enum E_RRP_PROFILE\s*\{.*?\};', core.read_bytes().decode('cp1251'), re.S).group(0)
fixture = ROOT / 'tools/test_activity_fixture.pwn'
amx = ROOT / 'tools/test_activity_fixture.amx'
report = ROOT / 'reports/test_activity.json'
source = r'''
#include <core>
#include <console>
#include <string>
#include <float>
#pragma dynamic 16384
native format(output[], size, const pattern[], {Float,_}:...);
#define MAX_PLAYERS 2
#define PLAYER_STATE_ONFOOT 1
#define PLAYER_STATE_DRIVER 2
#define PLAYER_STATE_PASSENGER 3
#define PLAYER_STATE_WASTED 7
#define PLAYER_STATE_SPECTATING 9
@@PROFILE_ENUM@@
new rrpProfile[MAX_PLAYERS][E_RRP_PROFILE];
new durableProfile[MAX_PLAYERS][E_RRP_PROFILE];
enum e_PLAYER_INFO { pID, pJailed, pJailTime, pHospital, pLevel, pJob, pPhousekey, pCar, pCar2, pCar3, pFamily, pNames[24] };
new PlayerInfo[MAX_PLAYERS][e_PLAYER_INFO], gPlayerLogged[MAX_PLAYERS];
enum e_HOUSE_INFO {hOwned, hOwner[24]};
new HouseInfo[3][e_HOUSE_INFO];
new testTime, testState[MAX_PLAYERS], testWorld[MAX_PLAYERS], testInterior[MAX_PLAYERS], testAFK[MAX_PLAYERS];
new Float:testPosition[MAX_PLAYERS][3];
new bool:testConnected[MAX_PLAYERS], bool:testNPC[MAX_PLAYERS], bool:testLoaded[MAX_PLAYERS];
new testLastDialog[MAX_PLAYERS], testCommitFail, testCommitAttempts, testCommitSuccess, testMessages, testDialogs;
new assertions, errors, scenarioStart, scenarios;
new testInput[1];
stock gettime() return testTime;
stock RRPSeason() return testTime / 2592000;
stock RRPToday() return (testTime + 10800) / 86400;
stock bool:IsPlayerConnected(playerid) return testConnected[playerid];
stock bool:IsPlayerNPC(playerid) return testNPC[playerid];
stock GetPlayerState(playerid) return testState[playerid];
stock GetPlayerVirtualWorld(playerid) return testWorld[playerid];
stock GetPlayerInterior(playerid) return testInterior[playerid];
stock GetPlayerPos(playerid, &Float:x, &Float:y, &Float:z)
{
    x = testPosition[playerid][0]; y = testPosition[playerid][1]; z = testPosition[playerid][2];
    return 1;
}
stock GetPVarInt(playerid, const name[])
{
    #pragma unused name
    return testAFK[playerid];
}
stock SendClientMessage(playerid, color, const message[])
{
    #pragma unused playerid, color, message
    testMessages++;
    return 1;
}
stock ShowPlayerDialog(playerid, dialogid, style, const caption[], const info[], const button1[], const button2[])
{
    #pragma unused style, caption, info, button1, button2
    testLastDialog[playerid] = dialogid;
    testDialogs++;
    return 1;
}
#define DIALOG_STYLE_MSGBOX 0
#define DIALOG_STYLE_TABLIST_HEADERS 5
stock bool:RRPReady(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return false;
    return testConnected[playerid] && testLoaded[playerid] && gPlayerLogged[playerid] == 1
        && rrpProfile[playerid][rpAccount] == PlayerInfo[playerid][pID];
}
stock TestPersist(playerid, const desired[E_RRP_PROFILE])
{
    for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) durableProfile[playerid][i] = desired[i];
    durableProfile[playerid][rpRevision]++;
    return 1;
}
stock TestReload(playerid)
{
    for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) rrpProfile[playerid][i] = durableProfile[playerid][i];
    testLoaded[playerid] = true;
    return 1;
}
stock bool:RRPCommit(playerid, const desired[E_RRP_PROFILE], const reason[])
{
    #pragma unused reason
    testCommitAttempts++;
    if(!RRPReady(playerid)) return false;
    if(desired[rpAccount] != rrpProfile[playerid][rpAccount] || desired[rpRevision] != rrpProfile[playerid][rpRevision]) return false;
    if(testCommitFail == 1) return false;
    if(testCommitFail == 2)
    {
        TestPersist(playerid, desired);
        testLoaded[playerid] = false;
        return false;
    }
    TestPersist(playerid, desired);
    TestReload(playerid);
    testCommitSuccess++;
    return true;
}
#include "../gamemodes/rrp/premium_activity.inc"
stock Check(bool:condition, const label[])
{
    assertions++;
    if(!condition) { errors++; printf("ASSERT_FAIL|%s\n", label); }
    return 1;
}
stock Begin() { scenarioStart = errors; return 1; }
stock End(const name[])
{
    scenarios++;
    if(errors == scenarioStart) printf("CASE_PASS|%s\n", name);
    else printf("CASE_FAIL|%s\n", name);
    return 1;
}
stock TestReset(now = 1700000000)
{
    testTime = now;
    testCommitFail = testCommitAttempts = testCommitSuccess = testMessages = testDialogs = 0;
    for(new playerid = 0; playerid < MAX_PLAYERS; playerid++)
    {
        for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) rrpProfile[playerid][i] = 0;
        for(new e_PLAYER_INFO:i = e_PLAYER_INFO:0; i < e_PLAYER_INFO; i++) PlayerInfo[playerid][i] = 0;
        for(new i = 0; i < 3; i++) testPosition[playerid][i] = 0.0;
        testConnected[playerid] = testLoaded[playerid] = true;
        testNPC[playerid] = false;
        gPlayerLogged[playerid] = 1;
        testState[playerid] = PLAYER_STATE_ONFOOT;
        testWorld[playerid] = testInterior[playerid] = testAFK[playerid] = testLastDialog[playerid] = 0;
        PlayerInfo[playerid][pID] = 41 + playerid;
        PlayerInfo[playerid][pPhousekey] = 255;
        format(PlayerInfo[playerid][pNames], 24, "Fixture_Player");
        rrpProfile[playerid][rpAccount] = 41 + playerid;
        rrpProfile[playerid][rpWallet] = 500;
        rrpProfile[playerid][rpRevision] = 3;
        rrpProfile[playerid][rpSeason] = RRPSeason();
        rrpProfile[playerid][rpDailyDay] = RRPToday();
        for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) durableProfile[playerid][i] = rrpProfile[playerid][i];
        RRPActivityReset(playerid);
    }
    for(new h = 0; h < sizeof(HouseInfo); h++) { HouseInfo[h][hOwned] = 0; HouseInfo[h][hOwner][0] = 0; }
    return 1;
}
stock TestDialog(dialogid, response = 1, listitem = 0)
{
    if(testLastDialog[0] != dialogid) return 0;
    testLastDialog[0] = 0;
    return RRPActivityDialog(0, dialogid, response, listitem, testInput);
}
stock TestCalendar()
{
    Begin(); TestReset();
    rrpProfile[0][rpWallet] = 777;
    rrpProfile[0][rpVip] = 3; rrpProfile[0][rpTitles] = 255; rrpProfile[0][rpTitle] = 3;
    rrpProfile[0][rpWardrobe] = 255; rrpProfile[0][rpGarage] = 63; rrpProfile[0][rpClaims] = 7; rrpProfile[0][rpQuests] = 63;
    rrpProfile[0][rpTotalMinutes] = 720;
    rrpProfile[0][rpSeason]--; rrpProfile[0][rpDailyDay]--;
    rrpProfile[0][rpSeasonXP] = 4000; rrpProfile[0][rpSeasonFree] = 1023; rrpProfile[0][rpSeasonPaid] = 1023; rrpProfile[0][rpSeasonPass] = 1;
    rrpProfile[0][rpDailyMinutes] = 90; rrpProfile[0][rpDailyDrive] = 9000; rrpProfile[0][rpDailyWalk] = 900; rrpProfile[0][rpDailyClaim] = 7;
    Check(RPPTouchCalendar(0), "calendar.commit");
    Check(rrpProfile[0][rpSeason] == RRPSeason() && rrpProfile[0][rpDailyDay] == RRPToday(), "calendar.current_keys");
    Check(rrpProfile[0][rpSeasonXP] == 0 && rrpProfile[0][rpSeasonFree] == 0 && rrpProfile[0][rpSeasonPaid] == 0 && rrpProfile[0][rpSeasonPass] == 0, "calendar.season_reset");
    Check(rrpProfile[0][rpDailyMinutes] == 0 && rrpProfile[0][rpDailyDrive] == 0 && rrpProfile[0][rpDailyWalk] == 0 && rrpProfile[0][rpDailyClaim] == 0, "calendar.daily_reset");
    Check(rrpProfile[0][rpWallet] == 777 && rrpProfile[0][rpVip] == 3 && rrpProfile[0][rpTitles] == 255 && rrpProfile[0][rpTitle] == 3 && rrpProfile[0][rpGarage] == 63 && rrpProfile[0][rpWardrobe] == 255, "calendar.rights_wallet_preserved");
    Check(rrpProfile[0][rpClaims] == 7 && rrpProfile[0][rpQuests] == 63 && rrpProfile[0][rpTotalMinutes] == 720, "calendar.permanent_history_preserved");
    Check(rrpProfile[0][rpRevision] == 4 && testCommitSuccess == 1, "calendar.one_commit");
    Check(RPPTouchCalendar(0) && testCommitSuccess == 1, "calendar.restart_no_repeated_reset");
    End("calendar-preserves-permanent-rights");

    Begin();
    new midnight = ((1700000000 + 10800) / 86400 + 1) * 86400 - 10800;
    TestReset(midnight - 1);
    rrpProfile[0][rpDailyMinutes] = 15; rrpProfile[0][rpSeasonXP] = 80; rrpProfile[0][rpSeasonPass] = 1;
    RRPShowDaily(0); testTime += 2; TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, 0);
    Check(rrpProfile[0][rpDailyDay] == RRPToday() && rrpProfile[0][rpDailyMinutes] == 0 && rrpProfile[0][rpDailyClaim] == 0, "midnight.new_day");
    Check(rrpProfile[0][rpWallet] == 500 && rrpProfile[0][rpSeasonXP] == 80 && rrpProfile[0][rpSeasonPass] == 1, "midnight.stale_claim_rejected_and_season_kept");
    End("moscow-midnight-stale-daily-dialog");

    Begin();
    new seasonEnd = (1700000000 / 2592000 + 1) * 2592000;
    TestReset(seasonEnd - 1); rrpProfile[0][rpSeasonXP] = 100; rrpProfile[0][rpSeasonPass] = 1;
    RRPShowSeasonTier(0, 0); testTime += 2; TestDialog(RRP_ACTIVITY_DLG_TIER);
    Check(rrpProfile[0][rpSeason] == RRPSeason() && rrpProfile[0][rpSeasonXP] == 0 && rrpProfile[0][rpSeasonPass] == 0, "season.boundary_reset");
    Check(rrpProfile[0][rpWallet] == 500 && rrpProfile[0][rpSeasonFree] == 0 && rrpProfile[0][rpSeasonPaid] == 0, "season.stale_quote_cannot_claim");
    End("season-boundary-stale-reward-dialog");
    return 1;
}
stock TestClaims()
{
    Begin(); TestReset(); rrpProfile[0][rpSeasonXP] = 100;
    RRPShowSeasonTier(0, 0); TestDialog(RRP_ACTIVITY_DLG_TIER);
    Check(rrpProfile[0][rpWallet] == 510 && rrpProfile[0][rpSeasonFree] == 1 && rrpProfile[0][rpSeasonPaid] == 0, "season.free_before_pass");
    RRPActivityClaimTier(0, 0);
    Check(rrpProfile[0][rpWallet] == 510, "season.free_replay_no_credit");
    new desired[E_RRP_PROFILE]; RRPActivityCopy(0, desired); desired[rpSeasonPass] = 1; RRPCommit(0, desired, "fixture_pass");
    RRPShowSeasonTier(0, 0); TestDialog(RRP_ACTIVITY_DLG_TIER);
    Check(rrpProfile[0][rpWallet] == 535 && rrpProfile[0][rpSeasonFree] == 1 && rrpProfile[0][rpSeasonPaid] == 1, "season.paid_only_after_upgrade");
    RRPShowSeasonTier(0, 0); TestDialog(RRP_ACTIVITY_DLG_TIER);
    Check(rrpProfile[0][rpWallet] == 535, "season.paid_replay_no_credit");
    End("free-then-premium-no-double-free-reward");

    Begin(); TestReset(); rrpProfile[0][rpSeasonXP] = 4000; rrpProfile[0][rpSeasonPass] = 1;
    for(new tier = 0; tier < 10; tier++) { RRPShowSeasonTier(0, tier); TestDialog(RRP_ACTIVITY_DLG_TIER); }
    Check(rrpProfile[0][rpWallet] == 1775, "season.all_explicit_prizes_total");
    Check(rrpProfile[0][rpSeasonFree] == 1023 && rrpProfile[0][rpSeasonPaid] == 1023, "season.ten_bounded_bits");
    new rev = rrpProfile[0][rpRevision];
    RRPActivityClaimTier(0, -1); RRPActivityClaimTier(0, 10); RRPActivityClaimTier(0, 2147483647);
    RRPShowSeason(0); TestDialog(RRP_ACTIVITY_DLG_SEASON, 1, -1);
    RRPShowSeason(0); TestDialog(RRP_ACTIVITY_DLG_SEASON, 1, 10);
    Check(rrpProfile[0][rpWallet] == 1775 && rrpProfile[0][rpRevision] == rev, "season.bad_tiers_no_mutation");
    End("season-bounds-and-all-ten-tier-prizes");

    Begin(); TestReset(); rrpProfile[0][rpDailyMinutes] = 15; rrpProfile[0][rpDailyDrive] = 2000; rrpProfile[0][rpDailyWalk] = 750;
    for(new task = 0; task < 3; task++) { RRPShowDaily(0); TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, task); }
    Check(rrpProfile[0][rpWallet] == 540 && rrpProfile[0][rpSeasonXP] == 400 && rrpProfile[0][rpDailyClaim] == 7, "daily.all_three_prizes_and_flags");
    for(new task = 0; task < 3; task++) RRPActivityClaimDaily(0, task);
    RRPActivityClaimDaily(0, -1); RRPActivityClaimDaily(0, 3);
    Check(rrpProfile[0][rpWallet] == 540 && rrpProfile[0][rpSeasonXP] == 400 && testCommitSuccess == 3, "daily.replays_and_bad_index");
    End("daily-task-payout-idempotence");

    Begin(); TestReset(); rrpProfile[0][rpWallet] = 999999995; rrpProfile[0][rpSeasonXP] = 100; rrpProfile[0][rpSeasonPass] = 1;
    RRPShowSeasonTier(0, 0); TestDialog(RRP_ACTIVITY_DLG_TIER);
    rrpProfile[0][rpDailyMinutes] = 15; RRPShowDaily(0); TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, 0);
    PlayerInfo[0][pLevel] = 5; RRPShowJourney(0); TestDialog(RRP_ACTIVITY_DLG_JOURNEY, 1, 0);
    Check(rrpProfile[0][rpWallet] == 999999995 && rrpProfile[0][rpSeasonXP] == 100, "wallet.overflow_no_credit");
    Check(rrpProfile[0][rpSeasonFree] == 0 && rrpProfile[0][rpSeasonPaid] == 0 && rrpProfile[0][rpDailyClaim] == 0 && rrpProfile[0][rpQuests] == 0 && testCommitAttempts == 0, "wallet.overflow_no_consumed_flags");
    End("wallet-overflow-keeps-all-rewards-unclaimed");

    Begin(); TestReset(); PlayerInfo[0][pLevel] = 5; PlayerInfo[0][pJob] = 1; PlayerInfo[0][pPhousekey] = 1;
    HouseInfo[1][hOwned] = 1; format(HouseInfo[1][hOwner], 24, "Fixture_Player");
    PlayerInfo[0][pCar] = 400; PlayerInfo[0][pFamily] = 1; rrpProfile[0][rpTotalMinutes] = 60;
    for(new task = 0; task < 6; task++) { RRPShowJourney(0); TestDialog(RRP_ACTIVITY_DLG_JOURNEY, 1, task); }
    Check(rrpProfile[0][rpWallet] == 600 && rrpProfile[0][rpQuests] == 63, "journey.six_actual_conditions");
    for(new task = 0; task < 6; task++) RRPActivityClaimJourney(0, task);
    RRPActivityClaimJourney(0, -1); RRPActivityClaimJourney(0, 6);
    Check(rrpProfile[0][rpWallet] == 600 && testCommitSuccess == 6, "journey.replays_and_bounds");
    TestReset(); PlayerInfo[0][pPhousekey] = 4096; Check(!RRPActivityJourneyReady(0, 2), "journey.house_overflow_guard");
    PlayerInfo[0][pPhousekey] = -1; Check(!RRPActivityJourneyReady(0, 2), "journey.house_negative_guard");
    PlayerInfo[0][pPhousekey] = 255; Check(!RRPActivityJourneyReady(0, 2), "journey.house_none_guard");
    PlayerInfo[0][pPhousekey] = 1; HouseInfo[1][hOwned] = 1; format(HouseInfo[1][hOwner], 24, "Different_Owner");
    Check(!RRPActivityJourneyReady(0, 2), "journey.renter_cannot_claim_owner_reward");
    End("onboarding-rewards-use-real-base-state-once");
    return 1;
}
stock TestMovement()
{
    Begin(); TestReset(); RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && testCommitAttempts == 0, "tick.first_sample_only");
    testTime += 60; testPosition[0][0] = 100.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 10 && rrpProfile[0][rpDailyMinutes] == 1 && rrpProfile[0][rpTotalMinutes] == 1 && rrpProfile[0][rpDailyWalk] == 100 && rrpProfile[0][rpDailyDrive] == 0, "tick.walk_credit");
    RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 10 && testCommitSuccess == 1, "tick.same_timestamp_no_duplicate");
    testTime += 60; testPosition[0][0] = 200.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 20 && rrpProfile[0][rpDailyWalk] == 200 && rrpProfile[0][rpDailyMinutes] == 2 && testCommitSuccess == 2, "tick.second_distinct_minute");
    End("verified-walk-progress-once-per-minute");

    Begin(); TestReset(); testState[0] = PLAYER_STATE_DRIVER; RRPActivityTick(0);
    testTime += 60; testPosition[0][0] = 2000.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpDailyDrive] == 2000 && rrpProfile[0][rpDailyWalk] == 0 && rrpProfile[0][rpDailyMinutes] == 1 && rrpProfile[0][rpSeasonXP] == 10, "tick.driver_credit_separate_from_walk");
    Check(RRPActivityDailyReady(0, 1) && !RRPActivityDailyReady(0, 2), "tick.driving_task_eligibility");
    End("verified-driver-progress");

    Begin();
    for(new variant = 0; variant < 18; variant++)
    {
        TestReset(); RRPActivityTick(0); testTime += 60; testPosition[0][0] = 100.0;
        switch(variant)
        {
            case 0: testAFK[0] = 3;
            case 1: testState[0] = PLAYER_STATE_WASTED;
            case 2: testState[0] = PLAYER_STATE_SPECTATING;
            case 3: testState[0] = PLAYER_STATE_PASSENGER;
            case 4: PlayerInfo[0][pJailed] = 1;
            case 5: PlayerInfo[0][pJailTime] = 1;
            case 6: PlayerInfo[0][pHospital] = 1;
            case 7: testWorld[0] = 1;
            case 8: testInterior[0] = 1;
            case 9: testPosition[0][0] = 10000.0;
            case 10: testPosition[0][0] = 0.0;
            case 11: testTime -= 6;
            case 12: testTime += 26;
            case 13: testNPC[0] = true;
            case 14: gPlayerLogged[0] = 0;
            case 15: testLoaded[0] = false;
            case 16: testConnected[0] = false;
            case 17: testState[0] = PLAYER_STATE_DRIVER;
        }
        Check(rrpProfile[0][rpSeasonXP] == 0, "guard.precondition_no_progress");
        RRPActivityTick(0);
        Check(rrpProfile[0][rpSeasonXP] == 0 && rrpProfile[0][rpDailyMinutes] == 0 && rrpProfile[0][rpDailyWalk] == 0 && rrpProfile[0][rpDailyDrive] == 0 && testCommitSuccess == 0, "guard.invalid_sample_no_progress");
    }
    End("eighteen-afk-state-location-cadence-account-guards");

    Begin(); TestReset(); RRPActivityTick(0); testTime += 60; testPosition[0][0] = 100.0;
    PlayerInfo[0][pID] = 42; rrpProfile[0][rpAccount] = 42; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && testCommitAttempts == 0, "account.slot_reuse_does_not_inherit_sample");
    testTime += 60; testPosition[0][0] = 200.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 10 && rrpProfile[0][rpDailyWalk] == 100, "account.new_session_has_own_next_sample");
    TestReset(); RRPActivityTick(0); testTime += 60; testPosition[0][0] = 100.0; RRPActivityReset(0); RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && testCommitAttempts == 0, "account.lifecycle_hook_discards_hidden_teleport_death_interval");
    Check(RRPActivityTick(-1) == 0 && RRPActivityTick(MAX_PLAYERS) == 0 && RRPActivityReset(-1) == 0 && RRPActivityReset(MAX_PLAYERS) == 0, "account.invalid_ids_no_array_access");
    End("session-and-lifecycle-reset-baselines");
    return 1;
}
stock TestFailures()
{
    Begin(); TestReset(); RRPActivityTick(0); testTime += 60; testPosition[0][0] = 100.0; testCommitFail = 1; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && testCommitAttempts == 1 && testCommitSuccess == 0, "commit.failed_minute_no_exposed_credit");
    testCommitFail = 0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && testCommitAttempts == 1, "commit.failed_sample_not_replayed_immediately");
    testTime += 60; testPosition[0][0] = 200.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 10 && rrpProfile[0][rpDailyWalk] == 100 && rrpProfile[0][rpTotalMinutes] == 1, "commit.only_next_fresh_minute_credited");
    End("failed-minute-commit-consumes-sample");

    Begin(); TestReset(); RRPActivityTick(0); testTime += 60; testPosition[0][0] = 100.0; testCommitFail = 2; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 0 && durableProfile[0][rpSeasonXP] == 10 && !testLoaded[0], "ambiguous.cache_stays_fail_closed");
    RRPActivityTick(0); TestReload(0); testCommitFail = 0; testTime += 60; testPosition[0][0] = 200.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 10 && rrpProfile[0][rpTotalMinutes] == 1, "ambiguous.reload_does_not_replay_confirmed_sample");
    testTime += 60; testPosition[0][0] = 300.0; RRPActivityTick(0);
    Check(rrpProfile[0][rpSeasonXP] == 20 && rrpProfile[0][rpTotalMinutes] == 2, "ambiguous.new_baseline_allows_only_new_sample");
    End("ambiguous-minute-commit-reload-no-double-progress");

    Begin(); TestReset(); rrpProfile[0][rpDailyMinutes] = 15; RRPShowDaily(0); testCommitFail = 2; TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, 0);
    Check(rrpProfile[0][rpWallet] == 500 && durableProfile[0][rpWallet] == 510 && durableProfile[0][rpDailyClaim] == 1 && !testLoaded[0], "ambiguous.claim_cache_not_exposed_early");
    TestReload(0); testCommitFail = 0; RRPShowDaily(0); TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, 0);
    Check(rrpProfile[0][rpWallet] == 510 && rrpProfile[0][rpDailyClaim] == 1 && testCommitSuccess == 0, "ambiguous.claim_flag_blocks_double_payout");
    End("ambiguous-reward-commit-reload-idempotence");

    Begin(); TestReset();
    for(new i = 0; i < 20; i++) { RRPShowDaily(0); RRPShowSeason(0); RRPShowJourney(0); }
    Check(rrpProfile[0][rpWallet] == 500 && rrpProfile[0][rpSeasonXP] == 0 && rrpProfile[0][rpTotalMinutes] == 0 && testCommitAttempts == 0, "menus.never_generate_progress_or_rewards");
    rrpProfile[0][rpDailyMinutes] = 15; RRPShowDaily(0); PlayerInfo[0][pID] = 42; rrpProfile[0][rpAccount] = 42; TestDialog(RRP_ACTIVITY_DLG_DAILY, 1, 0);
    Check(rrpProfile[0][rpWallet] == 500 && rrpProfile[0][rpDailyClaim] == 0 && testCommitAttempts == 0, "menus.stale_account_dialog_no_credit");
    Check(!RRPActivityDialog(0, 123, 1, 0, testInput), "menus.unowned_dialog_not_consumed");
    End("menu-spam-and-dialog-account-isolation");
    return 1;
}
main()
{
    TestCalendar(); TestClaims(); TestMovement(); TestFailures();
    printf("ACTIVITY_RESULT|scenarios=%d|assertions=%d|failures=%d\n", scenarios, assertions, errors);
    return errors;
}
'''
source = source.replace('@@PROFILE_ENUM@@', enum)
fixture.write_bytes(source.replace('\n', '\r\n').encode('cp1251'))
command = [str(PAWN), str(fixture), '-i/workspace/tooling/pawn/3.10.10-source/include', '-i'+str(ROOT/'pawno/include'), '-o'+str(amx), '-d3']
compiled = subprocess.run(command, cwd=ROOT/'tools', capture_output=True, timeout=60)
compile_log = compiled.stdout.decode('cp1251', errors='replace') + compiled.stderr.decode('cp1251', errors='replace')
(ROOT/'reports/test_activity_compile.log').write_text(compile_log, encoding='utf-8')
result = {'module':str(module), 'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(), 'fixture':str(fixture), 'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(), 'command':command, 'compile_exit':compiled.returncode, 'limitations':['Actual compiled activity Pawn runs in trusted 32-cell VM with deterministic game-native adapters and an explicit commit-failure adapter. It does not execute the live server, renderer, or production database. The native format adapter returns success rather than SA-MP output length; activity uses it only for messages. Lifecycle reset coverage in main is integrated by root, not executed by this standalone fixture.']}
if compiled.returncode == 0:
    executed = subprocess.run([str(VM), str(amx)], cwd=ROOT/'tools', capture_output=True, timeout=30)
    stdout = executed.stdout.decode('cp1251', errors='replace')
    stderr = executed.stderr.decode('cp1251', errors='replace')
    (ROOT/'reports/test_activity_run.log').write_text(stdout+stderr, encoding='utf-8')
    result.update(run_exit=executed.returncode, cases=re.findall(r'CASE_(PASS|FAIL)\|([^\r\n]+)', stdout), failures=re.findall(r'ASSERT_FAIL\|([^\r\n]+)',stdout))
    m=re.search(r'ACTIVITY_RESULT\|scenarios=(\d+)\|assertions=(\d+)\|failures=(\d+)',stdout)
    if m:result['summary']={k:int(v) for k,v in zip(['scenarios','assertions','failures'],m.groups())}
report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
if compiled.returncode:print(compile_log)
assert compiled.returncode == 0, 'Fixture compile failed'
if executed.returncode or not result.get('summary') or result['summary']['failures']:print(stdout+stderr)
assert executed.returncode == 0 and result.get('summary') and result['summary']['failures'] == 0, 'Activity tests failed'
