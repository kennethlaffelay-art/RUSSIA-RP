#!/usr/bin/env python3
"""Compile and execute the actual premium_shop.inc in the 32-cell Pawn VM.
Only SA-MP/streamer/core persistence boundaries are deterministic adapters.
No database, network, game server, imported executable, or client renderer runs.
"""
from pathlib import Path
import hashlib, json, re, subprocess, sys
ROOT = Path(__file__).resolve().parents[1]
PAWNCC = Path('/workspace/tooling/bin/pawncc')
RUNNER = Path('/workspace/tooling/pawn/pawnruns-standard')
INCLUDES = Path('/workspace/tooling/pawn/3.10.10-source/include')
OUT = ROOT / 'reports' / 'test_shop'
OUT.mkdir(parents=True, exist_ok=True)
shop = ROOT / 'gamemodes/rrp/premium_shop.inc'
core = ROOT / 'gamemodes/rrp/premium_core.inc'
activity = ROOT / 'gamemodes/rrp/premium_activity.inc'
core_text = core.read_bytes().decode('cp1251')
enum = re.search(r'enum E_RRP_PROFILE\s*\{.*?\};', core_text, re.S).group(0)
a = activity.read_bytes().decode('cp1251')
start = a.index('stock bool:RRPCalendarDesired(')
end = a.index('\nstock ', start + 10)
calendar = a[start:end]
fixture = r'''
#include <core>
#include <string>
#include <float>
native format(output[], size, const pattern[], {Float,_}:...);
#pragma dynamic 32768
#define MAX_PLAYERS 4
#define MAX_VEHICLES 32
#define INVALID_PLAYER_ID 65535
#define INVALID_VEHICLE_ID 65535
#define INVALID_STREAMER_ID 0
#define PLAYER_STATE_ONFOOT 1
#define PLAYER_STATE_DRIVER 2
#define PLAYER_STATE_WASTED 7
#define DIALOG_STYLE_MSGBOX 0
#define DIALOG_STYLE_LIST 2
#define DIALOG_STYLE_TABLIST_HEADERS 5
__ENUM__
new rrpProfile[MAX_PLAYERS][E_RRP_PROFILE];
enum pInfo {pID,pJailed,pJailTime,pHospital,pMember,pLeader,pkOdet,pChar,pNames[24]};
new PlayerInfo[MAX_PLAYERS][pInfo];
new gPlayerLogged[MAX_PLAYERS],PlayerCuffed[MAX_PLAYERS],Tazer[MAX_PLAYERS],TeamPain[MAX_PLAYERS];
enum v_info {Float:v_X,Float:v_Y,Float:v_Z,Float:v_A,Float:vMile,Float:vHealth,vLock};
new VEHICLE[MAX_VEHICLES][v_info];
new Float:Fuell[MAX_VEHICLES], valid_vehicles;
new bool:gConnected[MAX_PLAYERS],bool:gReady[MAX_PLAYERS],bool:gAdmin[MAX_PLAYERS];
new gPlayerState[MAX_PLAYERS],gInterior[MAX_PLAYERS],gWorld[MAX_PLAYERS];
new Float:gHealth[MAX_PLAYERS],Float:gPos[MAX_PLAYERS][3],Float:gAngle[MAX_PLAYERS];
new bool:gVehValid[MAX_VEHICLES],gVehModel[MAX_VEHICLES],bool:gOccupied[MAX_VEHICLES];
new Float:gVehPos[MAX_VEHICLES][3],bool:gIterValid[MAX_VEHICLES];
new gCreated,gDestroyed,gNewVehicle=10,gCreateFailure,gClock=1000000,gSeason=12,gDay=55;
new gCommitCalls,gCommitSuccess,gCommitFailure,gCreditCalls,gCreditResult=1,gCreditArgs[4];
new gParsed[3],gParseFailure,gLastDialog,gDialogCalls,gMessages,gLastSkin,gSkinCalls;
new bool:gLabelValid[64],gNextLabel=1,gLabels;
new gChecks,gFails,gScenarios;
stock gettime() return gClock;
stock RRPSeason() return gSeason;
stock RRPToday() return gDay;
stock bool:IsPlayerConnected(playerid) return playerid>=0 && playerid<MAX_PLAYERS && gConnected[playerid];
stock bool:IsPlayerAdmin(playerid) return playerid>=0 && playerid<MAX_PLAYERS && gAdmin[playerid];
stock bool:RRPReady(playerid) return playerid>=0 && playerid<MAX_PLAYERS && gReady[playerid]
    && gConnected[playerid] && gPlayerLogged[playerid] && rrpProfile[playerid][rpAccount]==PlayerInfo[playerid][pID];
stock bool:RRPCommit(playerid,const desired[E_RRP_PROFILE],const reason[])
{
    #pragma unused reason
    gCommitCalls++;
    if(gCommitFailure || !RRPReady(playerid) || desired[rpAccount]!=rrpProfile[playerid][rpAccount]
        || desired[rpRevision]!=rrpProfile[playerid][rpRevision] || desired[rpWallet]<0) return false;
    for(new E_RRP_PROFILE:i=E_RRP_PROFILE:0;i<E_RRP_PROFILE;i++) rrpProfile[playerid][i]=desired[i];
    rrpProfile[playerid][rpRevision]++;
    gCommitSuccess++;
    return true;
}
stock RRPCredit(caller,target,amount,receipt)
{
    gCreditCalls++;gCreditArgs[0]=caller;gCreditArgs[1]=target;gCreditArgs[2]=amount;gCreditArgs[3]=receipt;
    return gCreditResult;
}
__CALENDAR__
stock GetPlayerState(playerid) return gPlayerState[playerid];
stock GetPlayerInterior(playerid) return gInterior[playerid];
stock GetPlayerVirtualWorld(playerid) return gWorld[playerid];
stock GetPlayerHealth(playerid,&Float:health) {health=gHealth[playerid];return 1;}
stock GetPlayerPos(playerid,&Float:x,&Float:y,&Float:z) {x=gPos[playerid][0];y=gPos[playerid][1];z=gPos[playerid][2];return 1;}
stock GetPlayerFacingAngle(playerid,&Float:a) {a=gAngle[playerid];return 1;}
stock GetPVarInt(playerid,const name[]) {#pragma unused playerid,name
    return 0;
}
stock SendClientMessage(playerid,color,const message[]) {#pragma unused playerid,color,message
    gMessages++;return 1;
}
stock ShowPlayerDialog(playerid,dialogid,style,const caption[],const info[],const button1[],const button2[])
{#pragma unused playerid,style,caption,info,button1,button2
    gLastDialog=dialogid;gDialogCalls++;return 1;
}
stock bool:IsValidVehicle(vehicleid) return vehicleid>0 && vehicleid<MAX_VEHICLES && gVehValid[vehicleid];
stock GetVehicleModel(vehicleid) return IsValidVehicle(vehicleid)?gVehModel[vehicleid]:0;
stock GetVehiclePos(vehicleid,&Float:x,&Float:y,&Float:z) {x=gVehPos[vehicleid][0];y=gVehPos[vehicleid][1];z=gVehPos[vehicleid][2];return 1;}
stock bool:IsVehicleOccupied(vehicleid) return IsValidVehicle(vehicleid) && gOccupied[vehicleid];
stock CreateVehicle(model,Float:x,Float:y,Float:z,Float:a,color1,color2,respawn,addsiren=0)
{#pragma unused a,color1,color2,respawn,addsiren
    gCreated++;
    if(gCreateFailure) return INVALID_VEHICLE_ID;
    new v=gNewVehicle;
    if(v<=0 || v>=MAX_VEHICLES || gVehValid[v]) return INVALID_VEHICLE_ID;
    gVehValid[v]=true;gVehModel[v]=model;gVehPos[v][0]=x;gVehPos[v][1]=y;gVehPos[v][2]=z;
    return v;
}
stock DestroyVehicleEx(vehicleid)
{
    RRPShopVehicleGone(vehicleid);
    if(!IsValidVehicle(vehicleid)) return 0;
    gDestroyed++;gVehValid[vehicleid]=false;gIterValid[vehicleid]=false;return 1;
}
stock Iter_Contains(iterator,index) {#pragma unused iterator
    return gIterValid[index];
}
stock Iter_Add(iterator,index) {#pragma unused iterator
    gIterValid[index]=true;return 1;
}
stock SetVehicleVirtualWorld(vehicleid,world) {#pragma unused vehicleid,world
    return 1;
}
stock LinkVehicleToInterior(vehicleid,interior) {#pragma unused vehicleid,interior
    return 1;
}
stock SetVehicleParamsEx(vehicleid,engine,lights,alarm,doors,bonnet,boot,objective)
{#pragma unused vehicleid,engine,lights,alarm,doors,bonnet,boot,objective
    return 1;
}
stock ChangeVehicleColor(vehicleid,color1,color2) {#pragma unused vehicleid,color1,color2
    return 1;
}
stock bool:IsValidDynamic3DTextLabel(Text3D:label) return _:label>0 && _:label<64 && gLabelValid[_:label];
stock DestroyDynamic3DTextLabel(Text3D:label) {gLabelValid[_:label]=false;return 1;}
stock Text3D:CreateDynamic3DTextLabel(const text[],color,Float:x,Float:y,Float:z,Float:distance,player,vehicle,los,world,interior,viewer)
{#pragma unused text,color,x,y,z,distance,player,vehicle,los,world,interior,viewer
    new id=gNextLabel++;
    if(id>=64) return Text3D:0;
    gLabelValid[id]=true;gLabels++;return Text3D:id;
}
stock SetPlayerSkinEx(playerid,skin) {#pragma unused playerid
    gLastSkin=skin;gSkinCalls++;return 1;
}
stock sscanf(const input[],const pattern[],&a,&b,&c)
{#pragma unused input,pattern
    a=gParsed[0];b=gParsed[1];c=gParsed[2];return gParseFailure;
}
stock RRPShowSeason(playerid) {#pragma unused playerid
    return 1;
}
stock RRPShowDaily(playerid) {#pragma unused playerid
    return 1;
}
stock RRPShowJourney(playerid) {#pragma unused playerid
    return 1;
}
__SHOP_SOURCE__
stock Check(bool:condition,const description[])
{
    gChecks++;
    if(!condition) {new m[180];format(m,sizeof(m),"FAIL %s",description);print(m);gFails++;}
    return 1;
}
stock Setup()
{
    for(new p=0;p<MAX_PLAYERS;p++)
    {
        RRPShopReset(p);
        for(new E_RRP_PROFILE:i=E_RRP_PROFILE:0;i<E_RRP_PROFILE;i++) rrpProfile[p][i]=0;
        for(new pInfo:i=pInfo:0;i<pInfo;i++) PlayerInfo[p][i]=0;
        rrpProfile[p][rpAccount]=1000+p;PlayerInfo[p][pID]=1000+p;
        rrpProfile[p][rpWallet]=1000;rrpProfile[p][rpSeason]=gSeason;rrpProfile[p][rpDailyDay]=gDay;
        PlayerInfo[p][pChar]=46;gPlayerLogged[p]=1;gConnected[p]=true;gReady[p]=true;gAdmin[p]=false;
        gPlayerState[p]=PLAYER_STATE_ONFOOT;gInterior[p]=0;gWorld[p]=0;gHealth[p]=100.0;
        PlayerCuffed[p]=0;Tazer[p]=0;TeamPain[p]=0;
        gPos[p][0]=100.0;gPos[p][1]=100.0;gPos[p][2]=10.0;gAngle[p]=0.0;
    }
    for(new v=0;v<MAX_VEHICLES;v++)
    {
        gVehValid[v]=false;gVehModel[v]=0;gOccupied[v]=false;gIterValid[v]=false;
        rrpShopVehicleOwner[v]=0;rrpShopVehicleSession[v]=0;
    }
    gCommitCalls=0;gCommitSuccess=0;gCommitFailure=0;gCreditCalls=0;gCreditResult=1;
    gParseFailure=0;gCreated=0;gDestroyed=0;gCreateFailure=0;gNewVehicle=10;
    gDialogCalls=0;gMessages=0;gLastDialog=0;gSkinCalls=0;gLastSkin=0;
    gClock=1000000;gSeason=12;gDay=55;
    return 1;
}
stock Quote(kind,item)
{
    RRPShopDetail(0,kind,item);
    RRPShopConfirm(0);
    return 1;
}
main()
{
    new E_RRP_SHOP_KIND:kind, desired[E_RRP_PROFILE];
    Setup();gScenarios++;
    Check(RRPShopPrice(0,_:rskVip,1)==149,"silver full price");
    Check(RRPShopPrice(0,_:rskVip,2)==399,"gold full price");
    rrpProfile[0][rpVip]=1;
    Check(RRPShopPrice(0,_:rskVip,2)==250,"VIP upgrade charges only price difference");
    Check(RRPShopPrice(0,_:rskVip,1)==-1,"VIP duplicate rejected");
    rrpProfile[0][rpVip]=3;
    Check(RRPShopPrice(0,_:rskVip,1)==-1 && RRPShopPrice(0,_:rskVip,2)==-1,"VIP downgrades rejected");
    for(kind=rskVip;kind<=rskPass;kind++)
    {
        Check(RRPShopPrice(0,_:kind,-1)==-1,"negative catalog index rejected");
        Check(RRPShopPrice(0,_:kind,999)==-1,"oversized catalog index rejected");
    }
    Check(RRPShopBit(-1)==0 && RRPShopBit(30)==0 && RRPShopBit(0)==1,"bit bounds enforce 30bit masks");
    Setup();gScenarios++;
    RRPShopBuy(0);
    Check(gCommitCalls==0 && rrpProfile[0][rpWallet]==1000,"forged confirmation has no debit");
    RRPShopDetail(0,_:rskCar,0);
    Check(gLastDialog==RRP_SHOP_DETAIL && rrpShopQuoteStage[0]==1,"details snapshot quote before confirm");
    RRPShopBuy(0);
    Check(gCommitCalls==0,"details stage cannot directly execute purchase");
    Quote(_:rskCar,0);RRPShopBuy(0);
    Check(gCommitSuccess==1 && rrpProfile[0][rpWallet]==801,"confirmed actual body debits once");
    Check((rrpProfile[0][rpGarage]&1)!=0,"confirmed body grants owned car entitlement");
    RRPShopBuy(0);
    Check(gCommitSuccess==1 && rrpProfile[0][rpWallet]==801,"replayed confirmation cannot debit again");
    Check(RRPShopPrice(0,_:rskCar,0)==-1,"owned single good cannot be bought again");
    Setup();gScenarios++;
    Quote(_:rskCar,0);gClock+=61;RRPShopBuy(0);
    Check(gCommitCalls==0,"expired quote cannot debit");
    Setup();Quote(_:rskCar,0);gClock+=60;
    Check(RRPShopQuoteValid(0,2),"quote boundary valid at sixty seconds");
    Setup();Quote(_:rskCar,0);rrpShopSession[0]++;RRPShopBuy(0);
    Check(gCommitCalls==0,"stale session cannot purchase");
    Setup();Quote(_:rskCar,0);rrpProfile[0][rpAccount]=2000;PlayerInfo[0][pID]=2000;RRPShopBuy(0);
    Check(gCommitCalls==0,"reused player slot with another account cannot purchase");
    Setup();Quote(_:rskCar,0);RRPShopReset(0);RRPShopBuy(0);
    Check(gCommitCalls==0,"session reset invalidates quote");
    Setup();Quote(_:rskVip,2);rrpProfile[0][rpVip]=1;RRPShopBuy(0);
    Check(gCommitCalls==0,"VIP price change forces new quote");
    Setup();Quote(_:rskCar,0);rrpProfile[0][rpGarage]|=1;RRPShopBuy(0);
    Check(gCommitCalls==0,"ownership change forces new quote");
    Setup();Quote(_:rskCar,0);rrpProfile[0][rpWallet]=1;RRPShopBuy(0);
    Check(gCommitCalls==0 && rrpProfile[0][rpWallet]==1,"balance drift never produces negative wallet");
    Setup();Quote(_:rskCar,0);gReady[0]=false;RRPShopBuy(0);
    Check(gCommitCalls==0,"unready profile fails closed");
    Setup();Quote(_:rskCar,0);gCommitFailure=1;RRPShopBuy(0);
    Check(gCommitCalls==1 && gCommitSuccess==0 && rrpProfile[0][rpWallet]==1000 && !rrpProfile[0][rpGarage],"failed persistence leaves wallet and rights unchanged");
    Setup();gScenarios++;
    Quote(_:rskBundle,0);RRPShopBuy(0);
    Check(gCommitSuccess==1 && rrpProfile[0][rpWallet]==901,"starter bundle one debit");
    Check(rrpProfile[0][rpVip]==1 && (rrpProfile[0][rpGarage]&1) && (rrpProfile[0][rpWardrobe]&1),"bundle grants VIP fleet wardrobe together");
    Check((rrpProfile[0][rpClaims]&1) && RRPShopPrice(0,_:rskBundle,0)==-1,"bundle claim prevents duplicates");
    Setup();rrpProfile[0][rpVip]=3;RRPShopCopy(0,desired);RRPShopGrant(desired,_:rskBundle,2);
    Check(desired[rpVip]==3 && (desired[rpGarage]&7)==7,"driver bundle never downgrades VIP");
    Setup();gScenarios++;
    rrpProfile[0][rpSeasonXP]=175;rrpProfile[0][rpSeasonFree]=3;
    Quote(_:rskPass,0);RRPShopBuy(0);
    Check(rrpProfile[0][rpWallet]==800 && rrpProfile[0][rpSeasonPass]==1,"season pass price and boolean entitlement");
    Check(rrpProfile[0][rpSeasonXP]==175 && rrpProfile[0][rpSeasonFree]==3,"pass preserves current season progress");
    Check(RRPShopPrice(0,_:rskPass,0)==-1,"season pass duplicate rejected");
    Setup();Quote(_:rskPass,0);gSeason++;RRPShopBuy(0);
    Check(gCommitCalls==0,"season rollover invalidates old pass quote");
    Setup();rrpProfile[0][rpSeason]=gSeason-1;rrpProfile[0][rpSeasonPass]=1;rrpProfile[0][rpSeasonXP]=999;
    Quote(_:rskPass,0);RRPShopBuy(0);
    Check(rrpProfile[0][rpSeason]==gSeason && rrpProfile[0][rpSeasonXP]==0 && rrpProfile[0][rpSeasonPass]==1,"new season purchase resets only expired season state");
    Setup();gScenarios++;
    RRPShopEquip(0,_:rskSkin,0);
    Check(gCommitCalls==0 && gSkinCalls==0,"unowned skin cannot equip");
    rrpProfile[0][rpWardrobe]=1;PlayerInfo[0][pMember]=1;RRPShopEquip(0,_:rskSkin,0);
    Check(gCommitCalls==0,"wardrobe cannot replace faction uniform");
    PlayerInfo[0][pMember]=0;PlayerCuffed[0]=1;RRPShopEquip(0,_:rskSkin,0);
    Check(gCommitCalls==0,"wardrobe blocked while cuffed");
    PlayerCuffed[0]=0;RRPShopEquip(0,_:rskSkin,0);
    Check(gCommitSuccess==1 && rrpProfile[0][rpSkin]==46 && gLastSkin==46,"owned civilian outfit equipped via actual body");
    RRPShopEquip(0,_:rskSkin,-1);
    Check(rrpProfile[0][rpSkin]==0 && gLastSkin==PlayerInfo[0][pChar],"ordinary appearance restored without changing base saved skin");
    RRPShopEquip(0,_:rskTitle,7);
    Check(rrpProfile[0][rpTitle]==0,"unowned title cannot equip");
    rrpProfile[0][rpTitles]=128;RRPShopEquip(0,_:rskTitle,7);
    Check(rrpProfile[0][rpTitle]==8,"title selection is persistent one-based catalog ID");
    Setup();gScenarios++;
    Check(!RRPShopVehicleDeath(-1) && !RRPShopVehicleDeath(MAX_VEHICLES) && !RRPShopVehicleDeath(INVALID_VEHICLE_ID),"invalid vehicle IDs safe");
    Check(RRPShopVehicleAllowed(0,-1) && RRPShopVehicleAllowed(0,MAX_VEHICLES),"nonpremium invalid handles never gate base driver");
    rrpProfile[0][rpGarage]=1;gCreateFailure=1;RRPShopSpawnCar(0,0);
    Check(gCreated==1 && gDestroyed==0 && rrpShopVehicle[0]==INVALID_VEHICLE_ID,"failed native CreateVehicle never indexes invalid handle");
    gCreateFailure=0;RRPShopSpawnCar(0,0);
    Check(gCreated==2 && rrpShopVehicle[0]==10 && IsValidVehicle(10),"owned fleet creates one validated vehicle");
    Check(rrpShopVehicleOwner[10]==1 && rrpShopVehicleSession[10]==rrpShopSession[0],"fleet owner and session stamped");
    Check(Fuell[10]==100.0 && VEHICLE[9][vHealth]==1000.0 && gIterValid[10],"fleet initializes base vehicle bookkeeping after valid native result");
    Check(RRPShopVehicleAllowed(0,10) && !RRPShopVehicleAllowed(1,10),"fleet permits owner and rejects another driver");
    RRPShopVehicleDeath(10);
    Check(gDestroyed==1 && rrpShopVehicleOwner[10]==0 && rrpShopVehicle[0]==INVALID_VEHICLE_ID,"vehicle death cleans current fleet identity");
    Check((rrpProfile[0][rpGarage]&1)!=0,"vehicle death preserves paid entitlement");
    Setup();gScenarios++;
    rrpProfile[0][rpGarage]=1;PlayerInfo[0][pJailed]=1;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet cannot bypass jail");
    PlayerInfo[0][pJailed]=0;PlayerCuffed[0]=1;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet cannot bypass cuffs");
    PlayerCuffed[0]=0;gInterior[0]=1;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet cannot spawn into interior");
    gInterior[0]=0;gWorld[0]=9;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet cannot spawn into isolated world");
    gWorld[0]=0;gPlayerState[0]=PLAYER_STATE_DRIVER;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet cannot replace occupied current vehicle");
    gPlayerState[0]=PLAYER_STATE_ONFOOT;gPos[0][0]=3000.0;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet rejects world bound overflow");
    gPos[0][0]=100.0;gHealth[0]=0.0;RRPShopSpawnCar(0,0);
    Check(gCreated==0,"fleet rejects dead player");
    gHealth[0]=100.0;RRPShopSpawnCar(0,0);RRPShopSpawnCar(0,0);
    Check(gCreated==1,"spawn cooldown rejects immediate duplicate");
    Setup();gScenarios++;
    rrpProfile[0][rpGarage]=1;RRPShopSpawnCar(0,0);rrpShopSession[0]++;
    Check(RRPShopVehicleAllowed(1,10),"stale session mapping releases base ownership gate");
    Check(rrpShopVehicleOwner[10]==0 && gDestroyed==0,"stale session mapping cleanup never destroys a vehicle");
    Setup();rrpProfile[0][rpGarage]=1;RRPShopSpawnCar(0,0);gVehModel[10]=400;
    Check(!RRPShopVehicleDeath(10) && gDestroyed==0 && IsValidVehicle(10),"reused handle with another model not destroyed by death callback");
    Setup();rrpProfile[0][rpGarage]=1;RRPShopSpawnCar(0,0);gVehModel[10]=400;RRPShopReset(0);
    Check(gDestroyed==0 && IsValidVehicle(10),"reset never destroys mismatched recycled model");
    Setup();rrpProfile[0][rpGarage]=1;RRPShopSpawnCar(0,0);RRPShopReset(0);
    Check(gDestroyed==1 && rrpShopVehicleOwner[10]==0,"disconnect reset cleans current owned fleet");
    Setup();gScenarios++;
    RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==0,"nonRCON cannot reach credit core");
    gAdmin[0]=true;gParseFailure=1;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==0,"malformed credit command rejected");
    gParseFailure=0;gParsed[0]=1;gParsed[1]=-1;gParsed[2]=123;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==0,"negative manual credit rejected");
    gParsed[1]=50;gParsed[2]=0;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==0,"manual credit requires positive receipt");
    gParsed[2]=123;gParsed[0]=MAX_PLAYERS;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==0,"manual credit rejects invalid player ID");
    gParsed[0]=1;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==1 && gCreditArgs[0]==0 && gCreditArgs[1]==1 && gCreditArgs[2]==50 && gCreditArgs[3]==123,"valid manual command forwards exact actor target amount receipt");
    gCreditResult=2;RRPCreditCommand(0,"ignored");
    Check(gCreditCalls==2,"duplicate result is handled without independent shop balance mutation");
    Check(rrpProfile[1][rpWallet]==1000,"command wrapper never mutates profile itself");
    Setup();gScenarios++;
    RRPShopDialog(0,RRP_SHOP_CONFIRM,1,0,"");
    Check(gCommitCalls==0,"forged dialog confirm consumed without purchase");
    RRPShopDialog(0,RRP_SHOP_MAIN,1,999,"");
    Check(gCommitCalls==0 && gDialogCalls==0,"invalid main list selection does nothing");
    RRPShopDialog(0,RRP_SHOP_GARAGE,1,-1,"");
    Check(gCommitCalls==0,"negative garage selection does nothing");
    RRPShopDialog(0,RRP_SHOP_GARAGE,1,999,"");
    Check(gCommitCalls==0,"oversized garage selection does nothing");
    Check(!RRPShopDialog(0,999,1,0,""),"unrelated dialogs remain available to base mode");
    Check(!RRPShopQuoteValid(-1,2),"invalid player quote check fails before array access");
    new summary[256];
    format(summary,sizeof(summary),"{\"scenarios\":%d,\"assertions\":%d,\"failed\":%d}",gScenarios,gChecks,gFails);
    print(summary);
    return gFails;
}
'''
fixture = fixture.replace('{#pragma', '{\n    #pragma')
fixture = fixture.replace('__ENUM__', enum).replace('__CALENDAR__', calendar).replace('__SHOP_SOURCE__', shop.read_bytes().decode('cp1251'))
fixture_path = OUT / 'actual-shop.pwn'
fixture_path.write_bytes(fixture.encode('cp1251'))
amx = OUT / 'actual-shop.amx'
compiled = subprocess.run([str(PAWNCC),str(fixture_path),'-i'+str(INCLUDES),'-o'+str(amx),'-d3'],cwd=ROOT,capture_output=True,text=True)
(OUT / 'compile.log').write_text(compiled.stdout+compiled.stderr)
if compiled.returncode:
    print((compiled.stdout+compiled.stderr)[-10000:])
    raise SystemExit(compiled.returncode)
ran = subprocess.run([str(RUNNER),str(amx)],cwd=ROOT,capture_output=True,text=True,errors='replace',timeout=30)
(OUT / 'run.log').write_text(ran.stdout+ran.stderr)
print(ran.stdout)
if ran.stderr: print(ran.stderr)
summary = None
for match in re.findall(r'\{"scenarios":\d+,"assertions":\d+,"failed":\d+\}', ran.stdout):
    summary = json.loads(match)
report={'runner':str(RUNNER),'compiler':str(PAWNCC),'cell_size':32,'actual_include':str(shop),'source_inlined_verbatim':True,'actual_include_sha256':hashlib.sha256(shop.read_bytes()).hexdigest(),'calendar_helper_sha256':hashlib.sha256(calendar.encode('cp1251')).hexdigest(),'summary':summary,'compile_exit_code':compiled.returncode,'run_exit_code':ran.returncode,'limitations':['Runs actual Pawn shop/catalog/quote/equip/fleet/control bodies in 32-cell VM with deterministic SA-MP/streamer and persistence boundary adapters.','Does not run live server, database, network, client renderer or real sscanf plugin. Core transaction and payment idempotency are tested separately.']}
(OUT / 'report.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if ran.returncode==0 and summary and summary['failed']==0 else 1)
