#define FILTERSCRIPT

#include <a_samp>

#if defined FILTERSCRIPT

new NPC_taxitaxi;

public OnFilterScriptInit()
{
    print("Автобус");
    ConnectNPC("NPC_taxitaxi","NPC_taxitaxi");
    NPC_taxitaxi = CreateVehicle(437,920.5216,-2641.1040,13.3613,0.0000,0,0,5000);
    new Text3D:bot;
    bot = Create3DTextLabel( "Автобус\n{46ff00}Остров - Мэрия", 0xBFF600FF, 7.77, 7.77, 7.77, 80.0, 0, 1 );
    Attach3DTextLabelToVehicle( bot, NPC_taxitaxi, 0.0, 0.0, 3.0 );
    return 1;
}

public OnFilterScriptExit()
{
    print("NPC_taxitaxi Unloaded.");
    return 1;
}

#else
#endif

public OnPlayerSpawn(playerid)
{
    if(IsPlayerNPC(playerid))
    {
        new npcname[MAX_PLAYER_NAME];
        GetPlayerName(playerid, npcname, sizeof(npcname));
        if(!strcmp(npcname, "NPC_taxitaxi", true))
        {
            PutPlayerInVehicle(playerid, NPC_taxitaxi, 0);
            SetSpawnInfo(playerid,0,253,0.0,0.0,0.0,0.0,0,0,0,  0,0,0);
        }
        return 1;
    }
    return 1;
}
