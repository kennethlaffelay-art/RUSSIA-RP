//========================================== [ Anti-Cheat By H-U-N-T-E-R ] ==========================================
#if defined _ac_hunter_included
	#endinput
#endif
#define _ac_hunter_included
#pragma library anticheat

//========================================== [ PUBLIC ] ==========================================
forward OnCheatDetectForPlayer(playerid, code, const code_string[]);
forward OnMessageHunterGuard(const error_message[]);

//========================================= [ HEALTH ]
stock HAC_SetPlayerHealth(playerid, Float: ac_health)
	return CallRemoteFunction("ac_setplayerhealth","if", playerid, ac_health);
//========================================= [ ARMOUR ]
stock HAC_SetPlayerArmour(playerid, Float: ac_armour)
	return CallRemoteFunction("ac_setplayerarmour","if", playerid, ac_armour);
//========================================= [ POSITION ]
stock HAC_SetPlayerPos(playerid, Float: ac_pos_x, Float: ac_pos_y, Float: ac_pos_z)
	return CallRemoteFunction("ac_setplayerpos","ifff", playerid, ac_pos_x, ac_pos_y, ac_pos_z);

stock HAC_SetPlayerPosFindZ(playerid, Float: ac_pos_x, Float: ac_pos_y, Float: ac_pos_z)
	return CallRemoteFunction("ac_setplayerposfindz","ifff", playerid, ac_pos_x, ac_pos_y, ac_pos_z);
//========================================= [ MONEY ]
stock HAC_GivePlayerMoney(playerid, ac_money)
	return CallRemoteFunction("ac_giveplayermoney","id", playerid, ac_money);

stock HAC_GetPlayerMoney(playerid)
	return CallRemoteFunction("ac_getplayermoney","i", playerid);

stock HAC_ResetPlayerMoney(playerid)
	return CallRemoteFunction("ac_resetplayermoney","i", playerid);
//========================================= [ SPECTATE ]
stock HAC_TogglePlayerSpectate(playerid, ac_toggle)
	return CallRemoteFunction("ac_toggleplayerspectate","id", playerid, ac_toggle);
//========================================= [ VEHICLE ]
stock HAC_PutPlayerInVehicle(playerid, vehicleid, ac_seatid)
	return CallRemoteFunction("ac_putplayerinvehicle","idd", playerid, vehicleid, ac_seatid);

stock HAC_RemovePlayerFromVehicle(playerid)
	return CallRemoteFunction("ac_removeplayerfromvehicle","i", playerid);

stock HAC_SetVehicleHealth(vehicleid, Float: ac_health)
	return CallRemoteFunction("ac_setvehiclehealth","df", vehicleid, ac_health);

stock HAC_RepairVehicle(vehicleid)
	return CallRemoteFunction("ac_repairvehicle","d", vehicleid);
//========================================= [ SKIN ]
stock HAC_SetPlayerSkin(playerid, ac_skin)
	return CallRemoteFunction("ac_setplayerskin","id", playerid, ac_skin);
//========================================= [ INTERIOR ]
stock HAC_SetPlayerInterior(playerid, ac_interior)
	return CallRemoteFunction("ac_setplayerinterior","id", playerid, ac_interior);
//========================================= [ WORLD ]
stock HAC_SetPlayerVirtualWorld(playerid, ac_world)
	return CallRemoteFunction("ac_setplayervirtualworld","id", playerid, ac_world);
//========================================= [ SPECIAL_ACTION ]
stock HAC_SetPlayerSpecialAction(playerid, ac_action)
	return CallRemoteFunction("ac_setplayerspecialaction","id", playerid, ac_action);
//========================================= [ STYLE_FIGHT ]
stock HAC_SetPlayerFightingStyle(playerid, ac_style)
	return CallRemoteFunction("ac_setplayerfightingstyle","id", playerid, ac_style);
//========================================= [ WANTED_LEVEL ]
stock HAC_SetPlayerWantedLevel(playerid, ac_level)
	return CallRemoteFunction("ac_setplayerwantedlevel","id", playerid, ac_level);
//========================================= [ PLAYER_TIME ]
stock HAC_SetPlayerTime(playerid, ac_hour, ac_minute)
	return CallRemoteFunction("ac_setplayertime","idd", playerid, ac_hour, ac_minute);
//========================================= [ PLAYER_GUN ]
stock HAC_SetPlayerAmmo(playerid, ac_weapon, ac_ammo)
	return CallRemoteFunction("ac_setplayerammo","idd", playerid, ac_weapon, ac_ammo);
	
stock HAC_GivePlayerWeapon(playerid, weaponid_ac, ammo_ac)
	return CallRemoteFunction("ac_giveplayerweapon","idd", playerid, weaponid_ac, ammo_ac);
	
stock HAC_ResetPlayerWeapon(playerid)
	return CallRemoteFunction("ac_resetplayerweapon","i", playerid);
//========================================= [ PLAYER_TEAM ]
stock HAC_SetPlayerTeam(playerid, ac_team)
	return CallRemoteFunction("ac_setplayerteam","id", playerid, ac_team);
//========================================= [ SPAWN_PLAYER ]
stock HAC_SpawnPlayer(playerid)
	return CallRemoteFunction("ac_spawnplayer","i", playerid);
//========================================= [ SCORE_PLAYER ]
stock HAC_SetPlayerScore(playerid, ac_score)
	return CallRemoteFunction("ac_setplayerscore","id", playerid, ac_score);
//========================================= [ OTHER ]
stock HAC_EnableCarFriendFire()
	return CallRemoteFunction("ac_enablevehiclefriendlyfire","");
//========================================= [ CHECKPOINT ]
stock HAC_SetPlayerCheckPoint(ac_playerid, Float: ac_pos_x, Float: ac_pos_y, Float: ac_pos_z, Float: ac_pos_r)
	return CallRemoteFunction("ac_setplayercheckpoint","iffff", ac_playerid, ac_pos_x, ac_pos_y, ac_pos_z, ac_pos_r);
//========================================= [ VELOCITY ]
stock HAC_SetVehicleVelocity(vehicleid, Float: ac_speed_x, Float: ac_speed_y, Float: ac_speed_z)
	return CallRemoteFunction("ac_setvehiclevelocity","dfff", vehicleid, ac_speed_x, ac_speed_y, ac_speed_z);
	
stock HAC_SetVehicleAngularVelocity(vehicleid, Float: ac_speed_x, Float: ac_speed_y, Float: ac_speed_z)
	return CallRemoteFunction("ac_setvehicleangularvelocity","dfff", vehicleid, ac_speed_x, ac_speed_y, ac_speed_z);

stock HAC_EnableStuntBonusForAll(enable)
	return CallRemoteFunction("ac_enablestuntbonusforall", "d", enable);
	
stock HAC_EnableStuntBonusForPlayer(playerid, enable)
	return CallRemoteFunction("ac_enablestuntbonusforplayer", "id", playerid, enable);
	
stock HAC_DisableInteriorEnterExits()
	return CallRemoteFunction("ac_disableinteriorenterexits", "");
	
stock HAC_TogglePlayerControllable(playerid, ac_toggle)
	return CallRemoteFunction("ac_toggleplayercontrollable","id", playerid, ac_toggle);
//========================================== [ DEFINE ] ==========================================

#define SetPlayerHealth									HAC_SetPlayerHealth
#define SetPlayerArmour 								HAC_SetPlayerArmour
#define TogglePlayerControllable 						HAC_TogglePlayerControllable
#define SetPlayerPos 									HAC_SetPlayerPos
#define SetPlayerPosFindZ 								HAC_SetPlayerPosFindZ
#define GivePlayerMoney									HAC_GivePlayerMoney
#define GetPlayerMoney									HAC_GetPlayerMoney
#define ResetPlayerMoney								HAC_ResetPlayerMoney
#define TogglePlayerSpectating							HAC_TogglePlayerSpectate
#define PutPlayerInVehicle 								HAC_PutPlayerInVehicle
#define RemovePlayerFromVehicle							HAC_RemovePlayerFromVehicle
#define SetPlayerSkin   								HAC_SetPlayerSkin
#define SetPlayerFightingStyle  						HAC_SetPlayerFightingStyle
#define SetPlayerSpecialAction  						HAC_SetPlayerSpecialAction
#define SetPlayerWantedLevel  							HAC_SetPlayerWantedLevel
#define SetPlayerInterior   							HAC_SetPlayerInterior
#define SetPlayerVirtualWorld							HAC_SetPlayerVirtualWorld

#define SpawnPlayer   									HAC_SpawnPlayer
#define SetPlayerScore 									HAC_SetPlayerScore
#define SetPlayerAmmo   								HAC_SetPlayerAmmo
#define GivePlayerWeapon								HAC_GivePlayerWeapon
#define ResetPlayerWeapon								HAC_ResetPlayerWeapon	
#define SetVehicleHealth								HAC_SetVehicleHealth
#define RepairVehicle									HAC_RepairVehicle
#define EnableVehicleFriendlyFire						HAC_EnableCarFriendFire
#define SetVehicleVelocity								HAC_SetVehicleVelocity
#define SetVehicleAngularVelocity						HAC_SetVehicleAngularVelocity
#define SetPlayerCheckPoint								HAC_SetPlayerCheckPoint
#define EnableStuntBonusForAll                  	    HAC_EnableStuntBonusForAll
#define EnableStuntBonusForPlayer				        HAC_EnableStuntBonusForPlayer
#define DisableInteriorEnterExits						HAC_DisableInteriorEnterExits

stock OnForsedReloadHunterGuard(argument = 0)
	return CallRemoteFunction("_OnForsedReloadHunterGuard", "d", argument);
	
stock OnRecordAdminForHunterGuard(playerid)
	return CallRemoteFunction("_OnRecordAdminForHunterGuard", "d", playerid);
