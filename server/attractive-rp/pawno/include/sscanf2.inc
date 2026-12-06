/*
 *  sscanf 2.8.3
 *  Created by Y_Less, updated by Emmet_.
 *
 *  Version: MPL 1.1
 *
 *  The contents of this file are subject to the Mozilla Public License Version
 *  1.1 (the "License"); you may not use this file except in compliance with
 *  the License. You may obtain a copy of the License at
 *  [url]http://www.mozilla.org/MPL/[/url]
 *
 *  Software distributed under the License is distributed on an "AS IS" basis,
 *  WITHOUT WARRANTY OF ANY KIND, either express or implied. See the License
 *  for the specific language governing rights and limitations under the
 *  License.
 *
 *  The Original Code is the sscanf 2.0 SA:MP plugin.
 *
 *  The Initial Developer of the Original Code is Alex "Y_Less" Cole.
 *  Portions created by the Initial Developer are Copyright (C) 2010
 *  the Initial Developer. All Rights Reserved.
 *
 *  Contributor(s):
 *
 *  Special Thanks to:
 *
 *      SA:MP Team past, present and future
 */

#if !defined _INC_SSCANF
	#define _INC_SSCANF
#else
	#endinput
#endif

#if defined _inc_a_npc
	#pragma library sscanf
#elseif !defined _samp_included
	#error Please include <a_npc> or <a_samp> first.
#endif

#define SSCANF:%0(%1) forward sscanf_%0(%1);public sscanf_%0(%1)

#if defined sscanf
	#error sscanf (possibly the PAWN version) already defined.
#endif

native sscanf(const data[], const format[], {Float,_}:...);
native unformat(const data[], const format[], {Float,_}:...) = sscanf;
native SSCANF_Init(players, invalid, len);
native SSCANF_Join(playerid, const name[], npc);
native SSCANF_Leave(playerid);
native SSCANF_IsConnected(playerid);

native SSCANF_Option(const name[], value);

stock const
	SSCANF_QUIET[] = "SSCANF_QUIET",
	OLD_DEFAULT_NAME[] = "OLD_DEFAULT_NAME",
	MATCH_NAME_PARTIAL[] = "MATCH_NAME_PARTIAL",
	CELLMIN_ON_MATCHES[] = "CELLMIN_ON_MATCHES",
	OLD_DEFAULT_KUSTOM[] = "OLD_DEFAULT_KUSTOM",
	OLD_DEFAULT_CUSTOM[] = "OLD_DEFAULT_CUSTOM";

static stock
	bool:SSCANF_gInit = false,
	SSCANF_g_sPlayers[MAX_PLAYERS char];

#if defined _inc_a_npc
	forward SSCANF_PlayerCheck();

	/*
	  OnNPCModeInit

	  Called when the script starts if it is a NPC mode, sets up the system,
	  then calls the "real" OnNPCModeInit (using the new ALS 2 hook method).
	*/

	public OnNPCModeInit()
	{
		SSCANF_Init(MAX_PLAYERS, INVALID_PLAYER_ID, MAX_PLAYER_NAME);
		#if !defined SSCANF_NO_PLAYERS
			// Initialise the system.
			SSCANF_PlayerCheck();
			SetTimer("SSCANF_PlayerCheck", 1, 1);
		#endif
		#if defined SSCANF_OnNPCModeInit
			SSCANF_OnNPCModeInit();
		#endif
		return 1;
	}

	#if defined _ALS_OnNPCModeInit
		#undef OnNPCModeInit
	#else
		#define _ALS_OnNPCModeInit
	#endif
	#define OnNPCModeInit SSCANF_OnNPCModeInit
	#if defined SSCANF_OnNPCModeInit
		forward SSCANF_OnNPCModeInit();
	#endif

	/*
	  SSCANF_PlayerCheck

	  NPC modes have no "OnPlayerConnect callback, so we need to simulate one.
	*/

	#if !defined SSCANF_NO_PLAYERS
		public SSCANF_PlayerCheck()
		{
			for (new i = 0; i != MAX_PLAYERS; ++i)
			{
				if (IsPlayerConnected(i))
				{
					if (!SSCANF_g_sPlayers{i})
					{
						new
							name[MAX_PLAYER_NAME + 1];
						GetPlayerName(i, name, sizeof(name));
						// We have no way to know if they are an NPC or not!
						SSCANF_Join(i, name, 0);
						SSCANF_g_sPlayers{i} = 1;
					}
				}
				else
				{
					if (SSCANF_g_sPlayers{i})
					{
						SSCANF_Leave(i);
						SSCANF_g_sPlayers{i} = 0;
					}
				}
			}
		}
	#endif
#else
	/*
	  OnFilterScriptInit

	  Called when the script starts if it is a filterscript, sets up the system,
	  then calls the "real" OnFilterScriptInit (using the new ALS 2 hook
	  method).
	*/

	public OnFilterScriptInit()
	{
	    new
     		name[MAX_PLAYER_NAME + 1];

		SSCANF_Init(GetMaxPlayers(), INVALID_PLAYER_ID, MAX_PLAYER_NAME);
		SSCANF_gInit = true;

		// Check if there are any players that aren't initialized.
		for (new i = 0; i < MAX_PLAYERS; i ++)
		{
		    if (IsPlayerConnected(i) && !SSCANF_IsConnected(i))
		    {
		        GetPlayerName(i, name, sizeof(name));
		        SSCANF_Join(i, name, IsPlayerNPC(i));
		    }
		}

		#if defined SSCANF_OnFilterScriptInit
			SSCANF_OnFilterScriptInit();
		#endif
		return 1;
	}

	#if defined _ALS_OnFilterScriptInit
		#undef OnFilterScriptInit
	#else
		#define _ALS_OnFilterScriptInit
	#endif
	#define OnFilterScriptInit SSCANF_OnFilterScriptInit
	#if defined SSCANF_OnFilterScriptInit
		forward SSCANF_OnFilterScriptInit();
	#endif

	/*
	  OnGameModeInit

	  Called when the script starts if it is a gamemode.  This callback is also
	  called in filterscripts so we don't want to reinitialise the system in
	  that case.
	*/

	public OnGameModeInit()
	{
		if (!SSCANF_gInit)
		{
		    new
		        name[MAX_PLAYER_NAME + 1];

			SSCANF_Init(GetMaxPlayers(), INVALID_PLAYER_ID, MAX_PLAYER_NAME);
			SSCANF_gInit = true;

			// Check if there are any players that aren't initialized.
			for (new i = 0; i < MAX_PLAYERS; i ++)
			{
			    if (IsPlayerConnected(i) && !SSCANF_IsConnected(i))
			    {
			        GetPlayerName(i, name, sizeof(name));
			        SSCANF_Join(i, name, IsPlayerNPC(i));
			    }
			}
		}
		#if defined SSCANF_OnGameModeInit
			SSCANF_OnGameModeInit();
		#endif
		return 1;
	}

	#if defined _ALS_OnGameModeInit
		#undef OnGameModeInit
	#else
		#define _ALS_OnGameModeInit
	#endif
	#define OnGameModeInit SSCANF_OnGameModeInit
	#if defined SSCANF_OnGameModeInit
		forward SSCANF_OnGameModeInit();
	#endif

	/*
	  OnPlayerConnect

	  Called when a player connects.  Actually increments an internal count so
	  that if a script ends and "OnPlayerDisconnect" is called then "sscanf"
	  still knows that the player is really connected.  Also stores their name
	  internally.
	*/

	public OnPlayerConnect(playerid)
	{
		new
			name[MAX_PLAYER_NAME + 1];
		GetPlayerName(playerid, name, sizeof(name));
		SSCANF_Join(playerid, name, IsPlayerNPC(playerid));
		#if defined SSCANF_OnPlayerConnect
			SSCANF_OnPlayerConnect(playerid);
		#endif
		return 1;
	}

	#if defined _ALS_OnPlayerConnect
		#undef OnPlayerConnect
	#else
		#define _ALS_OnPlayerConnect
	#endif
	#define OnPlayerConnect SSCANF_OnPlayerConnect
	#if defined SSCANF_OnPlayerConnect
		forward SSCANF_OnPlayerConnect(playerid);
	#endif

	/*
	  OnPlayerDisconnect

	  Called when a player disconnects, or when a script is ended.
	*/

	public OnPlayerDisconnect(playerid, reason)
	{
		#if defined SSCANF_OnPlayerDisconnect
			SSCANF_OnPlayerDisconnect(playerid, reason);
		#endif
		SSCANF_Leave(playerid);
		return 1;
	}

	#if defined _ALS_OnPlayerDisconnect
		#undef OnPlayerDisconnect
	#else
		#define _ALS_OnPlayerDisconnect
	#endif
	#define OnPlayerDisconnect SSCANF_OnPlayerDisconnect
	#if defined SSCANF_OnPlayerDisconnect
		forward SSCANF_OnPlayerDisconnect(playerid, reason);
	#endif
#endif

#define SSCANF_Init
#define SSCANF_Join
#define SSCANF_Leave

#define extract%0->%1; EXTRN%1;unformat(_:EXTRZ:EXTRV:EXTRX:%0,#,%1,,);
#define unformat(_:EXTRZ:EXTRV:EXTRX:%0,#,%1);%2else if (unformat(_:EXTRV:EXTRX:%0,#,%1))

#define EXTRV:EXTRX:%0<%3>%4#,%9new%1,%2) EXTRY:%0%4#P<%3>,|||%1|||%2)
#define EXTRX:%0#,%9new%1,%2) EXTRY:%0#,|||%1|||%2)
#define EXTRY: EXTR8:EXTR9:EXTR0:EXTR1:EXTR2:EXTR3:EXTR4:

#define EXTR8:EXTR9:EXTR0:EXTR1:EXTR2:EXTR3:EXTR4:%0#%1,%2|||%6:%3=%9|||%4) %6_EXTRO:%0#%1,%2|||%3=%9|||%4)
#define EXTR9:EXTR0:EXTR1:EXTR2:EXTR3:EXTR4:%0#%1,%2|||%3=%9|||%4) __EXTRO:%0#%1,%2|||%3=%9|||%4)
#define EXTR0:EXTR1:EXTR2:EXTR3:EXTR4:%0#%1,%2|||%6:%3[%7]|||%4) %6_EXTRW:%0#%1,%2|||%3[%7]|||%4)
#define EXTR1:EXTR2:EXTR3:EXTR4:%0#%1,%2|||%3[%7]|||%4) __EXTRW:%0#%1,%2|||%3|||%4)
#define EXTR2:EXTR3:EXTR4:%0#%1,%2|||%6:%3|||%4) %6_EXTRN:%0#%1,%2|||%3|||%4)
#define EXTR3:EXTR4:%0#%1,,%2||||||%4) %0#%1,%2)
#define EXTR4:%0#%1,%2|||%3|||%4) __EXTRN:%0#%1,%2|||%3|||%4)

// Optional specifiers.
#define __EXTRO:%0#%1,%2|||%3=%9|||%4,%5) EXTRY:%0#%1I"("#%9")"#,%2,%3|||%4|||%5)
#define Float_EXTRO:%0#%1,%2|||%3=%9|||%4,%5) EXTRY:%0#%1F"("#%9")"#,%2,%3|||%4|||%5)
#define player_EXTRO:%0#%1,%2|||%3=%9|||%4,%5) EXTRY:%0#%1U"("#%9")"#,%2,%3|||%4|||%5)
#define string_EXTRO:%0#%1,%2|||%3[%7]=%9|||%4,%5) EXTRY:%0#%1S"("#%9")"#[%7],%2,%3|||%4|||%5)

// Normal specifiers (the double underscore is to work for "_:".
#define __EXTRN:%0#%1,%2|||%3|||%4,%5) EXTRY:%0#%1i,%2,%3|||%4|||%5)
#define Float_EXTRN:%0#%1,%2|||%3|||%4,%5) EXTRY:%0#%1f,%2,%3|||%4|||%5)
#define player_EXTRN:%0#%1,%2|||%3|||%4,%5) EXTRY:%0#%1u,%2,%3|||%4|||%5)
//#define string_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1s[%7],%2,%3|||%4|||%5)

// Array versions of normal specifiers.
#define __EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<i>[%7],%2,%3|||%4|||%5)
#define Float_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<f>[%7],%2,%3|||%4|||%5)
#define player_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<u>[%7],%2,%3|||%4|||%5)
#define string_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1s[%7],%2,%3|||%4|||%5)

// Get rid of excess leading space which causes warnings.
#define EXTRN%0new%1; new%1;

#if !defined string
    #define string:
#endif

#define player:%0;unformat(%1) %0;unformat(%1)

#define hex:%0;unformat(%1) %0;unformat(%1)
#define hex_EXTRO:%0#%1,%2|||%3=%9|||%4,%5) EXTRY:%0#%1H"("#%9")"#,%2,%3|||%4|||%5)
#define hex_EXTRN:%0#%1,%2|||%3|||%4,%5) EXTRY:%0#%1h,%2,%3|||%4|||%5)
#define hex_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<h>[%7],%2,%3|||%4|||%5)

#define bin:%0;unformat(%1) %0;unformat(%1)
#define bin_EXTRO:%0#%1,%2|||%3=%9|||%4,%5) EXTRY:%0#%1B"("#%9")"#,%2,%3|||%4|||%5)
#define bin_EXTRN:%0#%1,%2|||%3|||%4,%5) EXTRY:%0#%1b,%2,%3|||%4|||%5)
#define bin_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<b>[%7],%2,%3|||%4|||%5)

#define kustom:%0<%1> %0
#define kustom_EXTRO:%0#%1,%2|||%3<%8>=%9|||%4,%5) EXTRY:%0#%1K<%8>"("#%9")"#,%2,%3|||%4|||%5)
#define kustom_EXTRN:%0#%1,%2|||%3<%8>|||%4,%5) EXTRY:%0#%1k<%8>,%2,%3|||%4|||%5)
//#define bin_EXTRW:%0#%1,%2|||%3[%7]|||%4,%5) EXTRY:%0#%1a<b>[%7],%2,%3|||%4|||%5)

SSCANF:weapon(stringa[])
{
	// This function is VERY basic, needs VASTLY improving to detect variations.
	if ('0' <= stringa[0] <= '9')
	{
		new
			ret = strval(stringa);
		if (0 <= ret <= 18 || 22 <= ret <= 46)
		{
			return ret;
		}
	}
	else if (!strcmp(stringa, "Unarmed", true)) return 0;
	else if (!strcmp(stringa, "Brass Knuckles", true)) return 1;
	else if (!strcmp(stringa, "Golf Club", true)) return 2;
	else if (!strcmp(stringa, "Night Stick", true)) return 3;
	else if (!strcmp(stringa, "Knife", true)) return 4;
	else if (!strcmp(stringa, "Baseball Bat", true)) return 5;
	else if (!strcmp(stringa, "Shovel", true)) return 6;
	else if (!strcmp(stringa, "Pool cue", true)) return 7;
	else if (!strcmp(stringa, "Katana", true)) return 8;
	else if (!strcmp(stringa, "Chainsaw", true)) return 9;
	else if (!strcmp(stringa, "Purple Dildo", true)) return 10;
	else if (!strcmp(stringa, "White Dildo", true)) return 11;
	else if (!strcmp(stringa, "Long White Dildo", true)) return 12;
	else if (!strcmp(stringa, "White Dildo 2", true)) return 13;
	else if (!strcmp(stringa, "Flowers", true)) return 14;
	else if (!strcmp(stringa, "Cane", true)) return 15;
	else if (!strcmp(stringa, "Grenades", true)) return 16;
	else if (!strcmp(stringa, "Tear Gas", true)) return 17;
	else if (!strcmp(stringa, "Molotovs", true)) return 18;
	else if (!strcmp(stringa, "Pistol", true)) return 22;
	else if (!strcmp(stringa, "Silenced Pistol", true)) return 23;
	else if (!strcmp(stringa, "Desert Eagle", true)) return 24;
	else if (!strcmp(stringa, "Shotgun", true)) return 25;
	else if (!strcmp(stringa, "Sawn Off Shotgun", true)) return 26;
	else if (!strcmp(stringa, "Combat Shotgun", true)) return 27;
	else if (!strcmp(stringa, "Micro Uzi", true)) return 28;
	else if (!strcmp(stringa, "Mac 10", true)) return 28;
	else if (!strcmp(stringa, "MP5", true)) return 29;
	else if (!strcmp(stringa, "AK47", true)) return 30;
	else if (!strcmp(stringa, "M4", true)) return 31;
	else if (!strcmp(stringa, "Tec9", true)) return 32;
	else if (!strcmp(stringa, "Rifle", true)) return 33;
	else if (!strcmp(stringa, "Sniper Rifle", true)) return 34;
	else if (!strcmp(stringa, "RPG", true)) return 35;
	else if (!strcmp(stringa, "Missile Launcher", true)) return 36;
	else if (!strcmp(stringa, "Flame Thrower", true)) return 37;
	else if (!strcmp(stringa, "Minigun", true)) return 38;
	else if (!strcmp(stringa, "Sachel Charges", true)) return 39;
	else if (!strcmp(stringa, "Detonator", true)) return 40;
	else if (!strcmp(stringa, "Spray Paint", true)) return 41;
	else if (!strcmp(stringa, "Fire Extinguisher", true)) return 42;
	else if (!strcmp(stringa, "Camera", true)) return 43;
	else if (!strcmp(stringa, "Nightvision Goggles", true)) return 44;
	else if (!strcmp(stringa, "Thermal Goggles", true)) return 45;
	else if (!strcmp(stringa, "Parachute", true)) return 46;
	return -1;
}

SSCANF:vehicle(stringa[])
{
	// This function is VERY basic, needs VASTLY improving to detect variations.
	if ('0' <= stringa[0] <= '9')
	{
		new
			ret = strval(stringa);
		if (400 <= ret <= 611)
		{
			return ret;
		}
	}
	else if (!strcmp(stringa, "Landstalker", true)) return 400;
	else if (!strcmp(stringa, "Bravura", true)) return 401;
	else if (!strcmp(stringa, "Buffalo", true)) return 402;
	else if (!strcmp(stringa, "Linerunner", true)) return 403;
	else if (!strcmp(stringa, "Perenniel", true)) return 404;
	else if (!strcmp(stringa, "Sentinel", true)) return 405;
	else if (!strcmp(stringa, "Dumper", true)) return 406;
	else if (!strcmp(stringa, "Firetruck", true)) return 407;
	else if (!strcmp(stringa, "Trashmaster", true)) return 408;
	else if (!strcmp(stringa, "Stretch", true)) return 409;
	else if (!strcmp(stringa, "Manana", true)) return 410;
	else if (!strcmp(stringa, "Infernus", true)) return 411;
	else if (!strcmp(stringa, "Voodoo", true)) return 412;
	else if (!strcmp(stringa, "Pony", true)) return 413;
	else if (!strcmp(stringa, "Mule", true)) return 414;
	else if (!strcmp(stringa, "Cheetah", true)) return 415;
	else if (!strcmp(stringa, "Ambulance", true)) return 416;
	else if (!strcmp(stringa, "Leviathan", true)) return 417;
	else if (!strcmp(stringa, "Moonbeam", true)) return 418;
	else if (!strcmp(stringa, "Esperanto", true)) return 419;
	else if (!strcmp(stringa, "Taxi", true)) return 420;
	else if (!strcmp(stringa, "Washington", true)) return 421;
	else if (!strcmp(stringa, "Bobcat", true)) return 422;
	else if (!strcmp(stringa, "Mr Whoopee", true)) return 423;
	else if (!strcmp(stringa, "BF Injection", true)) return 424;
	else if (!strcmp(stringa, "Hunter", true)) return 425;
	else if (!strcmp(stringa, "Premier", true)) return 426;
	else if (!strcmp(stringa, "Enforcer", true)) return 427;
	else if (!strcmp(stringa, "Securicar", true)) return 428;
	else if (!strcmp(stringa, "Banshee", true)) return 429;
	else if (!strcmp(stringa, "Predator", true)) return 430;
	else if (!strcmp(stringa, "Bus", true)) return 431;
	else if (!strcmp(stringa, "Rhino", true)) return 432;
	else if (!strcmp(stringa, "Barracks", true)) return 433;
	else if (!strcmp(stringa, "Hotknife", true)) return 434;
	else if (!strcmp(stringa, "Article Trailer", true)) return 435;
	else if (!strcmp(stringa, "Previon", true)) return 436;
	else if (!strcmp(stringa, "Coach", true)) return 437;
	else if (!strcmp(stringa, "Cabbie", true)) return 438;
	else if (!strcmp(stringa, "Stallion", true)) return 439;
	else if (!strcmp(stringa, "Rumpo", true)) return 440;
	else if (!strcmp(stringa, "RC Bandit", true)) return 441;
	else if (!strcmp(stringa, "Romero", true)) return 442;
	else if (!strcmp(stringa, "Packer", true)) return 443;
	else if (!strcmp(stringa, "Monster", true)) return 444;
	else if (!strcmp(stringa, "Admiral", true)) return 445;
	else if (!strcmp(stringa, "Squallo", true)) return 446;
	else if (!strcmp(stringa, "Seasparrow", true)) return 447;
	else if (!strcmp(stringa, "Pizzaboy", true)) return 448;
	else if (!strcmp(stringa, "Tram", true)) return 449;
	else if (!strcmp(stringa, "Article Trailer 2", true)) return 450;
	else if (!strcmp(stringa, "Turismo", true)) return 451;
	else if (!strcmp(stringa, "Speeder", true)) return 452;
	else if (!strcmp(stringa, "Reefer", true)) return 453;
	else if (!strcmp(stringa, "Tropic", true)) return 454;
	else if (!strcmp(stringa, "Flatbed", true)) return 455;
	else if (!strcmp(stringa, "Yankee", true)) return 456;
	else if (!strcmp(stringa, "Caddy", true)) return 457;
	else if (!strcmp(stringa, "Solair", true)) return 458;
	else if (!strcmp(stringa, "Berkley's RC Van", true)) return 459;
	else if (!strcmp(stringa, "Skimmer", true)) return 460;
	else if (!strcmp(stringa, "PCJ-600", true)) return 461;
	else if (!strcmp(stringa, "Faggio", true)) return 462;
	else if (!strcmp(stringa, "Freeway", true)) return 463;
	else if (!strcmp(stringa, "RC Baron", true)) return 464;
	else if (!strcmp(stringa, "RC Raider", true)) return 465;
	else if (!strcmp(stringa, "Glendale", true)) return 466;
	else if (!strcmp(stringa, "Oceanic", true)) return 467;
	else if (!strcmp(stringa, "Sanchez", true)) return 468;
	else if (!strcmp(stringa, "Sparrow", true)) return 469;
	else if (!strcmp(stringa, "Patriot", true)) return 470;
	else if (!strcmp(stringa, "Quad", true)) return 471;
	else if (!strcmp(stringa, "Coastguard", true)) return 472;
	else if (!strcmp(stringa, "Dinghy", true)) return 473;
	else if (!strcmp(stringa, "Hermes", true)) return 474;
	else if (!strcmp(stringa, "Sabre", true)) return 475;
	else if (!strcmp(stringa, "Rustler", true)) return 476;
	else if (!strcmp(stringa, "ZR-350", true)) return 477;
	else if (!strcmp(stringa, "Walton", true)) return 478;
	else if (!strcmp(stringa, "Regina", true)) return 479;
	else if (!strcmp(stringa, "Comet", true)) return 480;
	else if (!strcmp(stringa, "BMX", true)) return 481;
	else if (!strcmp(stringa, "Burrito", true)) return 482;
	else if (!strcmp(stringa, "Camper", true)) return 483;
	else if (!strcmp(stringa, "Marquis", true)) return 484;
	else if (!strcmp(stringa, "Baggage", true)) return 485;
	else if (!strcmp(stringa, "Dozer", true)) return 486;
	else if (!strcmp(stringa, "Maverick", true)) return 487;
	else if (!strcmp(stringa, "SAN News Maverick", true)) return 488;
	else if (!strcmp(stringa, "Rancher", true)) return 489;
	else if (!strcmp(stringa, "FBI Rancher", true)) return 490;
	else if (!strcmp(stringa, "Virgo", true)) return 491;
	else if (!strcmp(stringa, "Greenwood", true)) return 492;
	else if (!strcmp(stringa, "Jetmax", true)) return 493;
	else if (!strcmp(stringa, "Hotring Racer", true)) return 494;
	else if (!strcmp(stringa, "Sandking", true)) return 495;
	else if (!strcmp(stringa, "Blista Compact", true)) return 496;
	else if (!strcmp(stringa, "Police Maverick", true)) return 497;
	else if (!strcmp(stringa, "Boxville", true)) return 498;
	else if (!strcmp(stringa, "Benson", true)) return 499;
	else if (!strcmp(stringa, "Mesa", true)) return 500;
	else if (!strcmp(stringa, "RC Goblin", true)) return 501;
	else if (!strcmp(stringa, "Hotring Racer", true)) return 502;
	else if (!strcmp(stringa, "Hotring Racer", true)) return 503;
	else if (!strcmp(stringa, "Bloodring Banger", true)) return 504;
	else if (!strcmp(stringa, "Rancher", true)) return 505;
	else if (!strcmp(stringa, "Super GT", true)) return 506;
	else if (!strcmp(stringa, "Elegant", true)) return 507;
	else if (!strcmp(stringa, "Journey", true)) return 508;
	else if (!strcmp(stringa, "Bike", true)) return 509;
	else if (!strcmp(stringa, "Mountain Bike", true)) return 510;
	else if (!strcmp(stringa, "Beagle", true)) return 511;
	else if (!strcmp(stringa, "Cropduster", true)) return 512;
	else if (!strcmp(stringa, "Stuntplane", true)) return 513;
	else if (!strcmp(stringa, "Tanker", true)) return 514;
	else if (!strcmp(stringa, "Roadtrain", true)) return 515;
	else if (!strcmp(stringa, "Nebula", true)) return 516;
	else if (!strcmp(stringa, "Majestic", true)) return 517;
	else if (!strcmp(stringa, "Buccaneer", true)) return 518;
	else if (!strcmp(stringa, "Shamal", true)) return 519;
	else if (!strcmp(stringa, "Hydra", true)) return 520;
	else if (!strcmp(stringa, "FCR-900", true)) return 521;
	else if (!strcmp(stringa, "NRG-500", true)) return 522;
	else if (!strcmp(stringa, "HPV1000", true)) return 523;
	else if (!strcmp(stringa, "Cement Truck", true)) return 524;
	else if (!strcmp(stringa, "Towtruck", true)) return 525;
	else if (!strcmp(stringa, "Fortune", true)) return 526;
	else if (!strcmp(stringa, "Cadrona", true)) return 527;
	else if (!strcmp(stringa, "FBI Truck", true)) return 528;
	else if (!strcmp(stringa, "Willard", true)) return 529;
	else if (!strcmp(stringa, "Forklift", true)) return 530;
	else if (!strcmp(stringa, "Tractor", true)) return 531;
	else if (!strcmp(stringa, "Combine Harvester", true)) return 532;
	else if (!strcmp(stringa, "Feltzer", true)) return 533;
	else if (!strcmp(stringa, "Remington", true)) return 534;
	else if (!strcmp(stringa, "Slamvan", true)) return 535;
	else if (!strcmp(stringa, "Blade", true)) return 536;
	else if (!strcmp(stringa, "Freight (Train)", true)) return 537;
	else if (!strcmp(stringa, "Brownstreak (Train)", true)) return 538;
	else if (!strcmp(stringa, "Vortex", true)) return 539;
	else if (!strcmp(stringa, "Vincent", true)) return 540;
	else if (!strcmp(stringa, "Bullet", true)) return 541;
	else if (!strcmp(stringa, "Clover", true)) return 542;
	else if (!strcmp(stringa, "Sadler", true)) return 543;
	else if (!strcmp(stringa, "Firetruck LA", true)) return 544;
	else if (!strcmp(stringa, "Hustler", true)) return 545;
	else if (!strcmp(stringa, "Intruder", true)) return 546;
	else if (!strcmp(stringa, "Primo", true)) return 547;
	else if (!strcmp(stringa, "Cargobob", true)) return 548;
	else if (!strcmp(stringa, "Tampa", true)) return 549;
	else if (!strcmp(stringa, "Sunrise", true)) return 550;
	else if (!strcmp(stringa, "Merit", true)) return 551;
	else if (!strcmp(stringa, "Utility Van", true)) return 552;
	else if (!strcmp(stringa, "Nevada", true)) return 553;
	else if (!strcmp(stringa, "Yosemite", true)) return 554;
	else if (!strcmp(stringa, "Windsor", true)) return 555;
	else if (!strcmp(stringa, "Monster \"A\"", true)) return 556;
	else if (!strcmp(stringa, "Monster \"B\"", true)) return 557;
	else if (!strcmp(stringa, "Uranus", true)) return 558;
	else if (!strcmp(stringa, "Jester", true)) return 559;
	else if (!strcmp(stringa, "Sultan", true)) return 560;
	else if (!strcmp(stringa, "Stratum", true)) return 561;
	else if (!strcmp(stringa, "Elegy", true)) return 562;
	else if (!strcmp(stringa, "Raindance", true)) return 563;
	else if (!strcmp(stringa, "RC Tiger", true)) return 564;
	else if (!strcmp(stringa, "Flash", true)) return 565;
	else if (!strcmp(stringa, "Tahoma", true)) return 566;
	else if (!strcmp(stringa, "Savanna", true)) return 567;
	else if (!strcmp(stringa, "Bandito", true)) return 568;
	else if (!strcmp(stringa, "Freight Flat Trailer (Train)", true)) return 569;
	else if (!strcmp(stringa, "Streak Trailer (Train)", true)) return 570;
	else if (!strcmp(stringa, "Kart", true)) return 571;
	else if (!strcmp(stringa, "Mower", true)) return 572;
	else if (!strcmp(stringa, "Dune", true)) return 573;
	else if (!strcmp(stringa, "Sweeper", true)) return 574;
	else if (!strcmp(stringa, "Broadway", true)) return 575;
	else if (!strcmp(stringa, "Tornado", true)) return 576;
	else if (!strcmp(stringa, "AT400", true)) return 577;
	else if (!strcmp(stringa, "DFT-30", true)) return 578;
	else if (!strcmp(stringa, "Huntley", true)) return 579;
	else if (!strcmp(stringa, "Stafford", true)) return 580;
	else if (!strcmp(stringa, "BF-400", true)) return 581;
	else if (!strcmp(stringa, "Newsvan", true)) return 582;
	else if (!strcmp(stringa, "Tug", true)) return 583;
	else if (!strcmp(stringa, "Petrol Trailer", true)) return 584;
	else if (!strcmp(stringa, "Emperor", true)) return 585;
	else if (!strcmp(stringa, "Wayfarer", true)) return 586;
	else if (!strcmp(stringa, "Euros", true)) return 587;
	else if (!strcmp(stringa, "Hotdog", true)) return 588;
	else if (!strcmp(stringa, "Club", true)) return 589;
	else if (!strcmp(stringa, "Freight Box Trailer (Train)", true)) return 590;
	else if (!strcmp(stringa, "Article Trailer 3", true)) return 591;
	else if (!strcmp(stringa, "Andromada", true)) return 592;
	else if (!strcmp(stringa, "Dodo", true)) return 593;
	else if (!strcmp(stringa, "RC Cam", true)) return 594;
	else if (!strcmp(stringa, "Launch", true)) return 595;
	else if (!strcmp(stringa, "Police Car (LSPD)", true)) return 596;
	else if (!strcmp(stringa, "Police Car (SFPD)", true)) return 597;
	else if (!strcmp(stringa, "Police Car (LVPD)", true)) return 598;
	else if (!strcmp(stringa, "Police Ranger", true)) return 599;
	else if (!strcmp(stringa, "Picador", true)) return 600;
	else if (!strcmp(stringa, "S.W.A.T.", true)) return 601;
	else if (!strcmp(stringa, "Alpha", true)) return 602;
	else if (!strcmp(stringa, "Phoenix", true)) return 603;
	else if (!strcmp(stringa, "Glendale Shit", true)) return 604;
	else if (!strcmp(stringa, "Sadler Shit", true)) return 605;
	else if (!strcmp(stringa, "Baggage Trailer \"A\"", true)) return 606;
	else if (!strcmp(stringa, "Baggage Trailer \"B\"", true)) return 607;
	else if (!strcmp(stringa, "Tug Stairs Trailer", true)) return 608;
	else if (!strcmp(stringa, "Boxville", true)) return 609;
	else if (!strcmp(stringa, "Farm Trailer", true)) return 610;
	else if (!strcmp(stringa, "Utility Trailer", true)) return 611;
	return -1;
}

// Fix the compiler crash when both the PAWN and Plugin versions of sscanf are
// found by renaming the old version at declaration.  (fixes.inc compatible
// naming scheme: "BAD_Function()").
#define sscanf(%0:...) BAD_sscanf(%0:...)
