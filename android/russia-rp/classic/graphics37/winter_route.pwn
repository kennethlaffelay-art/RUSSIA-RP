#include <open.mp>
new car;
forward Frame(p,step);
forward WaitCapture(p,step);
forward SpawnUser(playerid);
main() {}
public OnGameModeInit() {
    ManualVehicleEngineAndLights();
    AddPlayerClass(60,889.0,-2530.0,39.8,0.0,WEAPON_FIST,0,WEAPON_FIST,0,WEAPON_FIST,0);
    car=CreateVehicle(411,889.0,-2530.0,39.8,0,1,1,-1);
    return 1;
}
public OnPlayerConnect(playerid) {
    SetSpawnInfo(playerid,NO_TEAM,60,889.0,-2530.0,39.8,0.0,WEAPON_FIST,0,WEAPON_FIST,0,WEAPON_FIST,0);
    SetTimerEx("SpawnUser",1400,false,"i",playerid);return 1;
}
public SpawnUser(playerid) {SpawnPlayer(playerid);return 1;}
public OnPlayerRequestClass(playerid,classid) { return 1; }
public OnPlayerSpawn(playerid) {
    SetPlayerTime(playerid,13,0);SetPlayerWeather(playerid,1);
    SetTimerEx("Frame",1200,false,"ii",playerid,0);return 1;
}
public Frame(p,step) {
    switch(step) {
        case 0: {SetCameraBehindPlayer(p);}
        case 1: {
            SetPlayerPos(p,892.5,-2532.0,39.8);
            SetPlayerCameraPos(p,897.0,-2537.0,43.0);
            SetPlayerCameraLookAt(p,888.0,-2526.0,40.0);
        }
        case 2: {PutPlayerInVehicle(p,car,0);SetCameraBehindPlayer(p);SetVehicleParamsEx(car,1,0,0,0,0,0,0);}
        case 3: {SetVehicleVelocity(car,0.0,0.58,0.0);}
        case 4: {SetVehicleVelocity(car,0.0,0.0,0.0);SetPlayerTime(p,19,0);}
        case 5: {
            RemovePlayerFromVehicle(p);SetPlayerTime(p,13,0);SetPlayerPos(p,-136.2,645.7,12.7);
            SetCameraBehindPlayer(p);SetPlayerMapIcon(p,6,-102.0,632.0,12.0,55,0,MAPICON_GLOBAL);
        }
        case 6: {}
        case 7: {}
        default: {print("RRP QA END");return 1;}
    }
    printf("RRP QA FRAME %d",step);
    SetTimerEx("WaitCapture",250,false,"ii",p,step);return 1;
}
public WaitCapture(p,step) {
    new path[40];format(path,sizeof path,"frame-%d.ack",step);
    if(!fexist(path)) {SetTimerEx("WaitCapture",250,false,"ii",p,step);return 1;}
    fremove(path);SetTimerEx("Frame",300,false,"ii",p,step+1);return 1;
}
