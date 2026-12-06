#define RECORDING "NPC_taxitaxi" //- —читываем маршрут траспорта
#define RECORDING_TYPE 1 //- (2) - если записываем пешком
#include <a_npc> //- инклюд, который нужен дл€ ботов

main(){}

public OnRecordingPlaybackEnd() StartRecordingPlayback(RECORDING_TYPE, RECORDING);
#if RECORDING_TYPE == 1
public OnNPCEnterVehicle(vehicleid, seatid) StartRecordingPlayback(RECORDING_TYPE, RECORDING);
public OnNPCExitVehicle() StopRecordingPlayback();
#else
public OnNPCSpawn() StartRecordingPlayback(RECORDING_TYPE, RECORDING);
#endif
