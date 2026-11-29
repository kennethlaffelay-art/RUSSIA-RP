#include <open.mp>
new scooter, sedan;
forward StartRoute(p);
forward Frame(p,step);
forward AwaitCapture(p,step);
main() {}
public OnGameModeInit() {
    ManualVehicleEngineAndLights();
    AddPlayerClass(60,889.0,-2530.0,39.8,0.0,WEAPON_FIST,0,WEAPON_FIST,0,WEAPON_FIST,0);
    scooter=CreateVehicle(462,889.0,-2530.0,39.60,0.0,1,1,-1);
    return 1;
}
public OnPlayerConnect(playerid) {
    SetSpawnInfo(playerid,NO_TEAM,60,889.0,-2530.0,39.8,0.0,WEAPON_FIST,0,WEAPON_FIST,0,WEAPON_FIST,0);
    SetTimerEx("StartRoute",1500,false,"i",playerid);
    return 1;
}
public OnPlayerRequestClass(playerid,classid) {return 1;}
public StartRoute(p) {SpawnPlayer(p);return 1;}
public OnPlayerSpawn(playerid) {
    SetPlayerWeather(playerid,1);SetPlayerTime(playerid,22,0);
    SetTimerEx("Frame",1800,false,"ii",playerid,0);
    return 1;
}
stock Camera(p,Float:x,Float:y,Float:z,Float:tx,Float:ty,Float:tz) {
    SetPlayerCameraPos(p,x,y,z);SetPlayerCameraLookAt(p,tx,ty,tz);
}
public Frame(p,step) {
    if(!IsPlayerConnected(p))return 1;
    new Float:x,Float:y,Float:z;
    if(step<=13)GetVehiclePos(scooter,x,y,z);
    switch(step) {
        case 0: {PutPlayerInVehicle(p,scooter,0);SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);}
        case 1: {
            RemovePlayerFromVehicle(p);SetPlayerPos(p,x+4.0,y-2.0,z+0.4);
            TogglePlayerControllable(p,false);
            Camera(p,x,y-5.2,z+4.3,x,y+6.0,z);
        }
        case 2: SetVehicleParamsEx(scooter,1,1,0,0,0,0,0);
        case 3: SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);
        case 4: {Camera(p,x+10.0,y+5.0,z+3.0,x,y+5.0,z);}
        case 5: SetVehicleParamsEx(scooter,1,1,0,0,0,0,0);
        case 6: SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);
        case 7: {
            SetPlayerTime(p,15,0);
            SetPlayerPos(p,-135.0,646.0,12.7);
            SetPlayerMapIcon(p,1,-134.5114,650.3594,12.0310,55,0,MAPICON_LOCAL);
            SetPlayerMapIcon(p,2,-141.6046,616.4711,12.21,19,0,MAPICON_LOCAL);
            Camera(p,-135.0,644.5,13.5,-134.5114,650.3594,12.5);
        }
        case 8: {
            SetPlayerPos(p,2745.4907,-2431.1067,21.773);
            SetPlayerMapIcon(p,3,2745.4907,-2429.1067,21.773,17,0,MAPICON_LOCAL);
            Camera(p,2745.4907,-2435.1067,23.0,2745.4907,-2429.1067,22.2);
        }
        case 9: {
            SetPlayerTime(p,22,0);SetPlayerPos(p,x+2.0,y,z+0.3);
            TogglePlayerControllable(p,true);
            SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);
        }
        case 10: {
            PutPlayerInVehicle(p,scooter,0);
            Camera(p,x,y+0.3,z+1.6,x,y+6.0,z+0.05);
            SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);
        }
        case 11: SetVehicleParamsEx(scooter,1,1,0,0,0,0,0);
        case 12: SetVehicleParamsEx(scooter,1,0,0,0,0,0,0);
        case 13: {
            RemovePlayerFromVehicle(p);
            DestroyVehicle(scooter);
            sedan=CreateVehicle(411,x,y,z+0.4,0.0,1,1,-1);
            SetPlayerPos(p,x+6.0,y-5.0,z+0.4);
            TogglePlayerControllable(p,false);
            Camera(p,x,y+7.9,z+24.0,x,y+8.0,z);
            SetVehicleParamsEx(sedan,1,0,0,0,0,0,0);
        }
        case 14: SetVehicleParamsEx(sedan,1,1,0,0,0,0,0);
        case 15: SetVehicleParamsEx(sedan,1,0,0,0,0,0,0);
        case 16: {
            SetPlayerTime(p,13,0);
            SetPlayerPos(p,2745.4907,-2431.1067,21.773);
            RemovePlayerMapIcon(p,3);
            SetPlayerMapIcon(p,3,2745.4907,-2429.1067,21.773,50,0,MAPICON_LOCAL);
            Create3DTextLabel("Магазин 24/7",0xFFFF00FF,2745.4907,-2429.1067,22.1,15.0,0);
            Camera(p,2745.4907,-2435.1067,23.0,2745.4907,-2429.1067,22.2);
        }
        case 17: {
            SetPlayerPos(p,-136.2,645.7,12.7);
            TogglePlayerControllable(p,false);
            Camera(p,-135.0,644.5,13.5,-134.5114,650.3594,12.5);
            SetPlayerMapIcon(p,6,-102.0,632.0,12.0,55,0,MAPICON_GLOBAL);
        }
        case 18: { /* Hold whilst the legend opens. */ }
        case 19: RemovePlayerMapIcon(p,6);
        case 20: SetPlayerMapIcon(p,6,-119.0,660.0,12.0,55,0,MAPICON_GLOBAL);
        case 21: RemovePlayerMapIcon(p,6);
        default: {print("RRP QA END");return 1;}
    }
    printf("RRP QA FRAME %d",step);
    SetTimerEx("AwaitCapture",250,false,"ii",p,step);
    return 1;
}
public AwaitCapture(p,step) {
    new name[32];format(name,sizeof name,"frame-%d.ack",step);
    if(!fexist(name)) {SetTimerEx("AwaitCapture",250,false,"ii",p,step);return 1;}
    fremove(name);SetTimerEx("Frame",300,false,"ii",p,step+1);
    return 1;
}
