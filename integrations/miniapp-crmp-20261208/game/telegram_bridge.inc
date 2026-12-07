// Server-only optional bridge. No gameplay/account-table writes and no HTTP.
// UTF-8 authoring source; builder encodes this include to the gamemode's CP1251.
#if defined _tgl_bridge_included
    #endinput
#endif
#define _tgl_bridge_included
#include "tgl_sha256.inc"
#define TGL_DIALOG_BASE 31900
#define TGL_DIALOG_COUNT 80
#define TGL_SLOTS 33
#define TGL_WAIT 1
#define TGL_PROMPT 2
#define TGL_APPROVED 3

enum E_TGL_JOB {
    bool:TGL_ACTIVE,TGL_PLAYER,TGL_EPOCH,TGL_UID,TGL_PHASE,TGL_SEQUENCE,
    bool:TGL_PENDING,bool:TGL_READING,TGL_SENT_TICK,TGL_NEXT_TICK,
    TGL_ACTION[17],TGL_REQUEST[65],TGL_CLAIM[65],TGL_CONFIRM[65],TGL_TGID[21],TGL_EXPIRES,TGL_DIALOG_ID
};
new TGLJob[TGL_SLOTS][E_TGL_JOB];
new TGLSession[MAX_PLAYERS],TGLCooldown[MAX_PLAYERS],TGLDialogSerial[MAX_PLAYERS];
new bool:TGLCooldownArmed[MAX_PLAYERS];
new TGLDatabase,TGLTimer,TGLCounter,TGLNextBootTick;
new bool:TGLConfigured,bool:TGLReady;
new bool:TGLConfigInvalid;
new TGLServer[33],TGLBoot[65],TGLServiceKey[65],TGLLookupKey[65];
forward TGLTick();
forward TGLQueueResponse(slot,sequence);

stock bool:TGLIdentifier(const value[])
{
    new n=strlen(value);if(n<1||n>32)return false;
    for(new i=0;i<n;i++)if(!(value[i]>='a'&&value[i]<='z')&&!(value[i]>='0'&&value[i]<='9')&&value[i]!='_'&&value[i]!='-')return false;
    return true;
}
stock bool:TGLUnsigned(const text[],&result)
{
    new n=strlen(text);result=0;if(n<1||n>10||(n>1&&text[0]=='0'))return false;
    for(new i=0;i<n;i++){
        new d=text[i]-'0';if(d<0||d>9||result>214748364||(result==214748364&&d>7))return false;
        result=result*10+d;
    }return true;
}
stock bool:TGLTelegramID(const text[])
{
    new n=strlen(text);if(n<1||n>16||text[0]=='0')return false;
    for(new i=0;i<n;i++)if(text[i]<'0'||text[i]>'9')return false;
    return n<16||strcmp(text,"4503599627370495")<=0;
}
stock bool:TGLFresh(issued,expires)
{
    new now=gettime();return issued>0&&expires>=now&&issued<=now+30&&issued>=now-60&&expires<=now+360;
}
stock bool:TGLValidSession(slot)
{
    if(slot<=0||slot>=TGL_SLOTS||!TGLJob[slot][TGL_ACTIVE])return false;
    new p=TGLJob[slot][TGL_PLAYER];
    return p>=0&&p<MAX_PLAYERS&&IsPlayerConnected(p)&&IsPlayerLogged(p)
        &&GetPlayerAccountID(p)>0&&GetPlayerAccountID(p)==TGLJob[slot][TGL_UID]
        &&TGLSession[p]==TGLJob[slot][TGL_EPOCH];
}
stock TGLFindPlayer(playerid)
{
    for(new slot=1;slot<TGL_SLOTS;slot++)if(TGLJob[slot][TGL_ACTIVE]&&TGLJob[slot][TGL_PLAYER]==playerid)return slot;
    return -1;
}
stock bool:TGLNewRequest(output[65])
{
    if(!TGLConfigured||TGLCounter>=2147483646)return false;
    new text[110];format(text,sizeof text,"RRP-NONCE-1|%s|%d",TGLBoot,++TGLCounter);
    return TGL_HMACASCII(TGLServiceKey,text,output);
}
stock bool:TGLQueueInsert(const request[],epoch,uid,const action[],const argument[],issued,const mac[])
{
#if defined TGL_FIXTURE
    return TGLQAInsert(request,epoch,uid,action,argument,issued,mac);
#else
    new query[1150];
    mysql_format(TGLDatabase,query,sizeof query,"INSERT INTO miniapp_game_requests(request_id,server_id,boot_id,session_epoch,account_id,action,argument,issued_at,mac) VALUES('%e','%e','%e',%d,%d,'%e','%e',%d,'%e')",request,TGLServer,TGLBoot,epoch,uid,action,argument,issued,mac);
    return mysql_tquery(TGLDatabase,query)!=0;
#endif
}
stock bool:TGLSendDetached(epoch,uid,const action[],const argument[])
{
    new request[65],canonical[512],mac[65],issued=gettime();
    if(!TGLNewRequest(request))return false;
    format(canonical,sizeof canonical,"RRP-QUEUE-REQ-1|%s|%s|%s|%d|%d|%s|%s|%d",request,TGLServer,TGLBoot,epoch,uid,action,argument,issued);
    if(!TGL_HMACASCII(TGLServiceKey,canonical,mac))return false;
    return TGLQueueInsert(request,epoch,uid,action,argument,issued,mac);
}
stock bool:TGLSubmit(slot,const action[],const argument[])
{
    if(slot<0||slot>=TGL_SLOTS||!TGLJob[slot][TGL_ACTIVE]||(slot&&!TGLValidSession(slot)))return false;
    new request[65],canonical[512],mac[65],issued=gettime();
    if(!TGLNewRequest(request))return false;
    format(canonical,sizeof canonical,"RRP-QUEUE-REQ-1|%s|%s|%s|%d|%d|%s|%s|%d",request,TGLServer,TGLBoot,TGLJob[slot][TGL_EPOCH],TGLJob[slot][TGL_UID],action,argument,issued);
    if(!TGL_HMACASCII(TGLServiceKey,canonical,mac)||!TGLQueueInsert(request,TGLJob[slot][TGL_EPOCH],TGLJob[slot][TGL_UID],action,argument,issued,mac))return false;
    format(TGLJob[slot][TGL_REQUEST],65,"%s",request);format(TGLJob[slot][TGL_ACTION],17,"%s",action);
    TGLJob[slot][TGL_SEQUENCE]=TGLCounter;TGLJob[slot][TGL_PENDING]=true;TGLJob[slot][TGL_READING]=false;
    TGLJob[slot][TGL_SENT_TICK]=GetTickCount();TGLJob[slot][TGL_NEXT_TICK]=GetTickCount()+750;return true;
}
stock TGLClearSlot(slot,bool:cancel=false)
{
    if(slot<1||slot>=TGL_SLOTS)return 0;
    if(TGLJob[slot][TGL_ACTIVE]) {
        new p=TGLJob[slot][TGL_PLAYER];
        if(cancel&&TGLConfigured){
            if(TGLJob[slot][TGL_CLAIM][0])TGLSendDetached(TGLJob[slot][TGL_EPOCH],TGLJob[slot][TGL_UID],"cancel",TGLJob[slot][TGL_CLAIM]);
            else TGLSendDetached(TGLJob[slot][TGL_EPOCH],TGLJob[slot][TGL_UID],"cancel","-");
        }
        if(p>=0&&p<MAX_PLAYERS&&TGLJob[slot][TGL_DIALOG_ID]&&GetPlayerData(p,P_LAST_DIALOG)==TGLJob[slot][TGL_DIALOG_ID])SetPlayerData(p,P_LAST_DIALOG,INVALID_DIALOG_ID);
    }
    for(new i=0;i<E_TGL_JOB;i++)TGLJob[slot][i]=0;return 1;
}
stock TGLSessionChanged(playerid)
{
    new slot=TGLFindPlayer(playerid);if(slot>0)TGLClearSlot(slot,true);
    if(TGLSession[playerid]>=2147483646){TGLReady=false;return 0;}
    TGLSession[playerid]++;return 1;
}
stock TGLSetLogged(playerid,bool:value)
{
    if(IsPlayerLogged(playerid)!=value)TGLSessionChanged(playerid);
    SetPlayerData(playerid,P_LOGGED,value);return 1;
}
stock TGLFail(slot)
{
    if(slot==0){TGLReady=false;TGLJob[0][TGL_ACTIVE]=false;TGLNextBootTick=GetTickCount()+30000;return 1;}
    if(TGLValidSession(slot))SendClientMessage(TGLJob[slot][TGL_PLAYER],-1,"[Telegram] Связь с сервисом недоступна. Проверьте результат в Mini App.");
    return TGLClearSlot(slot,true);
}
stock TGLBeginBoot()
{
    for(new i=0;i<E_TGL_JOB;i++)TGLJob[0][i]=0;
    TGLJob[0][TGL_ACTIVE]=true;TGLJob[0][TGL_PLAYER]=INVALID_PLAYER_ID;
    if(!TGLSubmit(0,TGLReady?"heartbeat":"boot","-"))TGLFail(0);return 1;
}
stock bool:TGLHandleReply(slot,sequence,const request[],const server[],const boot[],epoch,uid,const action[],const status[],const claim[],const telegram[],const nonce[],expires,issued,const mac[])
{
    if(slot<0||slot>=TGL_SLOTS||!TGLJob[slot][TGL_ACTIVE]||!TGLJob[slot][TGL_PENDING]||TGLJob[slot][TGL_SEQUENCE]!=sequence)return false;
    if(slot&&!TGLValidSession(slot)){TGLClearSlot(slot,true);return false;}
    if(strcmp(request,TGLJob[slot][TGL_REQUEST])||strcmp(server,TGLServer)||strcmp(boot,TGLBoot)||epoch!=TGLJob[slot][TGL_EPOCH]||uid!=TGLJob[slot][TGL_UID]||strcmp(action,TGLJob[slot][TGL_ACTION]))return false;
    if(!TGLFresh(issued,expires))return false;
    new canonical[512],expected[65];
    format(canonical,sizeof canonical,"RRP-QUEUE-RESP-1|%s|%s|%s|%d|%d|%s|%s|%s|%s|%s|%d|%d",request,server,boot,epoch,uid,action,status,claim,telegram,nonce,expires,issued);
    if(!TGL_HMACASCII(TGLServiceKey,canonical,expected)||!TGL_EqualMAC(expected,mac))return false;
    // No unsigned/unrecognised response may consume the pending operation.
    TGLJob[slot][TGL_PENDING]=false;TGLJob[slot][TGL_READING]=false;
    if(slot==0){
        if(strcmp(status,"OK")){TGLFail(0);return true;}
        TGLReady=true;TGLJob[0][TGL_ACTIVE]=false;TGLNextBootTick=GetTickCount()+15000;return true;
    }
    new p=TGLJob[slot][TGL_PLAYER];
    if(strcmp(status,"PROMPT")&&strcmp(status,"WAIT")&&strcmp(status,"CHECK")&&strcmp(status,"LINKED")&&strcmp(status,"ALREADY_LINKED")){
        SendClientMessage(p,-1,"[Telegram] Привязка не подтверждена. Проверьте код или начните заново в Mini App.");TGLClearSlot(slot,true);return true;
    }
    if(!TGL_IsHex64(claim)||!TGLTelegramID(telegram)||(!TGL_IsHex64(nonce)&&strcmp(nonce,"-"))){TGLFail(slot);return true;}
    if(!strcmp(status,"ALREADY_LINKED")&&!strcmp(action,"claim")&&TGLJob[slot][TGL_PHASE]==TGL_WAIT){
        SendClientMessage(p,-1,"[Telegram] Этот аккаунт уже привязан к указанному Telegram.");TGLClearSlot(slot);return true;
    }
    if(!strcmp(status,"PROMPT")&&!strcmp(action,"claim")&&TGL_IsHex64(nonce)){
        format(TGLJob[slot][TGL_CLAIM],65,"%s",claim);format(TGLJob[slot][TGL_CONFIRM],65,"%s",nonce);format(TGLJob[slot][TGL_TGID],21,"%s",telegram);
        TGLJob[slot][TGL_PHASE]=TGL_PROMPT;TGLJob[slot][TGL_EXPIRES]=expires;
        new body[330];format(body,sizeof body,"Привязать текущий игровой аккаунт к Telegram ID %s?\n\nПодтвердите только свой Telegram. Затем подтвердите аккаунт в Mini App.\nПароль от игры вводить не нужно.",telegram);
        TGLDialogSerial[p]=(TGLDialogSerial[p]+1)%TGL_DIALOG_COUNT;
        TGLJob[slot][TGL_DIALOG_ID]=TGL_DIALOG_BASE+TGLDialogSerial[p];
        RRP_Dialog(p,TGLJob[slot][TGL_DIALOG_ID],DIALOG_STYLE_MSGBOX,"Россия | Привязка Telegram",body,"Подтвердить","Отмена");return true;
    }
    if(strcmp(claim,TGLJob[slot][TGL_CLAIM])||strcmp(telegram,TGLJob[slot][TGL_TGID])){TGLFail(slot);return true;}
    if(!strcmp(status,"LINKED")&&!strcmp(action,"validate")&&TGLJob[slot][TGL_PHASE]==TGL_APPROVED){
        SendClientMessage(p,-1,"[Telegram] Аккаунт привязан. Обновите статистику в Mini App.");TGLClearSlot(slot);return true;
    }
    if(!strcmp(status,"WAIT")&&(!strcmp(action,"approve")||!strcmp(action,"status"))&&TGLJob[slot][TGL_PHASE]==TGL_APPROVED){
        TGLJob[slot][TGL_NEXT_TICK]=GetTickCount()+2000;TGLJob[slot][TGL_EXPIRES]=expires;return true;
    }
    if(!strcmp(status,"CHECK")&&!strcmp(action,"status")&&TGLJob[slot][TGL_PHASE]==TGL_APPROVED&&TGL_IsHex64(nonce)){
        new argument[131];format(argument,sizeof argument,"%s:%s",claim,nonce);
        if(!TGLValidSession(slot)||!TGLSubmit(slot,"validate",argument))TGLFail(slot);return true;
    }
    SendClientMessage(p,-1,"[Telegram] Привязка не подтверждена. Проверьте код или начните заново в Mini App.");TGLClearSlot(slot,true);return true;
}
stock TGLReadText(const field[],output[],size){return cache_get_field_content(0,field,output,TGLDatabase,size);}
public TGLQueueResponse(slot,sequence)
{
    if(slot<0||slot>=TGL_SLOTS||!TGLJob[slot][TGL_ACTIVE]||TGLJob[slot][TGL_SEQUENCE]!=sequence)return 1;
    TGLJob[slot][TGL_READING]=false;if(!cache_get_row_count(TGLDatabase))return 1;
    new request[65],server[33],boot[65],epochText[11],uidText[11],action[17],status[17],claim[65],telegram[21],nonce[65],expiresText[11],issuedText[11],mac[65];
    TGLReadText("request_id",request,sizeof request);TGLReadText("server_id",server,sizeof server);TGLReadText("boot_id",boot,sizeof boot);
    TGLReadText("session_epoch",epochText,sizeof epochText);TGLReadText("account_id",uidText,sizeof uidText);
    TGLReadText("action",action,sizeof action);TGLReadText("status",status,sizeof status);TGLReadText("claim_id",claim,sizeof claim);
    TGLReadText("telegram_id",telegram,sizeof telegram);TGLReadText("confirmation_nonce",nonce,sizeof nonce);
    TGLReadText("expires_at",expiresText,sizeof expiresText);TGLReadText("issued_at",issuedText,sizeof issuedText);TGLReadText("mac",mac,sizeof mac);
    new epoch,uid,expires,issued;if(!TGLUnsigned(epochText,epoch)||!TGLUnsigned(uidText,uid)||!TGLUnsigned(expiresText,expires)||!TGLUnsigned(issuedText,issued))return 1;
    TGLHandleReply(slot,sequence,request,server,boot,epoch,uid,action,status,claim,telegram,nonce,expires,issued,mac);return 1;
}
public TGLTick()
{
    if(!TGLConfigured)return 1;new tick=GetTickCount();
    if(!TGLJob[0][TGL_ACTIVE]&&tick-TGLNextBootTick>=0)TGLBeginBoot();
    for(new slot=0;slot<TGL_SLOTS;slot++){
        if(!TGLJob[slot][TGL_ACTIVE])continue;
        if(slot&&!TGLValidSession(slot)){TGLClearSlot(slot,true);continue;}
        if(TGLJob[slot][TGL_PENDING]){
            if(tick-TGLJob[slot][TGL_SENT_TICK]>20000){TGLFail(slot);continue;}
            if(TGLJob[slot][TGL_READING]||tick-TGLJob[slot][TGL_NEXT_TICK]<0)continue;
            TGLJob[slot][TGL_NEXT_TICK]=tick+1000;TGLJob[slot][TGL_READING]=true;
            new query[420];mysql_format(TGLDatabase,query,sizeof query,"SELECT request_id,server_id,boot_id,session_epoch,account_id,action,status,claim_id,telegram_id,confirmation_nonce,expires_at,issued_at,mac FROM miniapp_game_responses WHERE request_id='%e' AND server_id='%e' AND boot_id='%e' LIMIT 1",TGLJob[slot][TGL_REQUEST],TGLServer,TGLBoot);
            if(!mysql_tquery(TGLDatabase,query,"TGLQueueResponse","ii",slot,TGLJob[slot][TGL_SEQUENCE]))TGLJob[slot][TGL_READING]=false;
        }else if(slot){
            if(TGLJob[slot][TGL_EXPIRES]&&gettime()>TGLJob[slot][TGL_EXPIRES]){TGLFail(slot);continue;}
            if(TGLJob[slot][TGL_PHASE]==TGL_APPROVED&&tick-TGLJob[slot][TGL_NEXT_TICK]>=0){if(!TGLSubmit(slot,"status",TGLJob[slot][TGL_CLAIM]))TGLFail(slot);}
        }
    }return 1;
}
stock TGLDialog(playerid,dialogid,response)
{
    if(dialogid<TGL_DIALOG_BASE||dialogid>=TGL_DIALOG_BASE+TGL_DIALOG_COUNT)return 0;
    new slot=TGLFindPlayer(playerid);if(slot<1)return 1;
    if(!TGLValidSession(slot)){TGLClearSlot(slot,true);return 1;}
    if(TGLJob[slot][TGL_PHASE]!=TGL_PROMPT||TGLJob[slot][TGL_DIALOG_ID]!=dialogid||GetPlayerData(playerid,P_LAST_DIALOG)!=dialogid)return 1;
    if(gettime()>TGLJob[slot][TGL_EXPIRES]){TGLClearSlot(slot,true);return 1;}
    SetPlayerData(playerid,P_LAST_DIALOG,INVALID_DIALOG_ID);
    if(!response){TGLClearSlot(slot,true);SendClientMessage(playerid,-1,"[Telegram] Привязка отменена.");return 1;}
    TGLJob[slot][TGL_PHASE]=TGL_APPROVED;
    new argument[131];format(argument,sizeof argument,"%s:%s",TGLJob[slot][TGL_CLAIM],TGLJob[slot][TGL_CONFIRM]);
    if(!TGLSubmit(slot,"approve",argument))TGLFail(slot);
    else SendClientMessage(playerid,-1,"[Telegram] Подтвердите свой игровой аккаунт в Mini App.");return 1;
}
CMD:telegram(playerid,params[])
{
    if(!IsPlayerConnected(playerid)||!IsPlayerLogged(playerid)||GetPlayerAccountID(playerid)<=0)return 1;
    if(!TGLConfigured||!TGLReady)return SendClientMessage(playerid,-1,"[Telegram] Сервис привязки временно недоступен.");
    if(strlen(params)!=6)return SendClientMessage(playerid,-1,"[Telegram] Введите /telegram и ровно 6 цифр кода из Mini App.");
    for(new i=0;i<6;i++)if(params[i]<'0'||params[i]>'9')return SendClientMessage(playerid,-1,"[Telegram] Код должен содержать ровно 6 цифр.");
    if(TGLCooldownArmed[playerid]&&GetTickCount()-TGLCooldown[playerid]<10000)return SendClientMessage(playerid,-1,"[Telegram] Подождите 10 секунд перед повтором.");
    TGLCooldownArmed[playerid]=true;TGLCooldown[playerid]=GetTickCount();new old=TGLFindPlayer(playerid);if(old>0)TGLClearSlot(old,true);
    new slot=-1;for(new i=1;i<TGL_SLOTS;i++)if(!TGLJob[i][TGL_ACTIVE]){slot=i;break;}
    if(slot<0)return SendClientMessage(playerid,-1,"[Telegram] Сервис занят. Повторите попытку немного позже.");
    new lookup[65];if(!TGL_HMACASCII(TGLLookupKey,params,lookup))return 1;
    TGLJob[slot][TGL_ACTIVE]=true;TGLJob[slot][TGL_PLAYER]=playerid;TGLJob[slot][TGL_EPOCH]=TGLSession[playerid];
    TGLJob[slot][TGL_UID]=GetPlayerAccountID(playerid);TGLJob[slot][TGL_PHASE]=TGL_WAIT;
    if(!TGLSubmit(slot,"claim",lookup))TGLFail(slot);
    else SendClientMessage(playerid,-1,"[Telegram] Код передан на проверку. Дождитесь окна подтверждения.");return 1;
}

stock TGLReadConfigValue(const row[],const key[],output[],size)
{
    new n=strlen(key);if(strfind(row,key)!=0||row[n]!='=')return 0;
    if(strlen(row)-n-1>=size){TGLConfigInvalid=true;output[0]=0;return -1;}
    format(output,size,"%s",row[n+1]);return 1;
}
stock TGLInit()
{
    TGLConfigured=false;TGLReady=false;TGLConfigInvalid=false;
    if(!fexist("telegram_bridge.ini"))return 1;
    new File:file=fopen("telegram_bridge.ini",io_read);if(!file)return 1;
    new row[260],enabled[4],host[65],user[65],database[65],password[129],portText[7];
    while(fread(file,row)){
        new n=strlen(row);while(n>0&&(row[n-1]=='\r'||row[n-1]=='\n'))row[--n]=0;
        TGLReadConfigValue(row,"enabled",enabled,sizeof enabled);TGLReadConfigValue(row,"host",host,sizeof host);
        TGLReadConfigValue(row,"user",user,sizeof user);TGLReadConfigValue(row,"database",database,sizeof database);
        TGLReadConfigValue(row,"password",password,sizeof password);TGLReadConfigValue(row,"port",portText,sizeof portText);
        TGLReadConfigValue(row,"server_id",TGLServer,sizeof TGLServer);TGLReadConfigValue(row,"service_key",TGLServiceKey,sizeof TGLServiceKey);
        TGLReadConfigValue(row,"lookup_key",TGLLookupKey,sizeof TGLLookupKey);
    }fclose(file);
    new port;if(TGLConfigInvalid||strcmp(enabled,"1")||!TGLIdentifier(TGLServer)||!TGL_IsHex64(TGLServiceKey)||!TGL_IsHex64(TGLLookupKey)||!strcmp(TGLServiceKey,TGLLookupKey)||!TGLUnsigned(portText,port)||port<1||port>65535||!host[0]||!user[0]||!database[0]||!password[0])return 1;
    TGLDatabase=mysql_connect(host,user,database,password,port,false,1);
    for(new i=0;i<sizeof password;i++)password[i]=0;
    if(TGLDatabase<=0||mysql_errno(TGLDatabase)){if(TGLDatabase>0)mysql_close(TGLDatabase);TGLDatabase=0;print("[Telegram] Bridge database unavailable; game remains operational.");return 1;}
    new text[100];format(text,sizeof text,"RRP-BOOT-1|%d|%d",gettime(),GetTickCount());
    if(!TGL_HMACASCII(TGLServiceKey,text,TGLBoot)){mysql_close(TGLDatabase);TGLDatabase=0;return 1;}
    TGLConfigured=true;TGLBeginBoot();TGLTimer=SetTimer("TGLTick",500,true);
    print("[Telegram] Signed account-link bridge configured.");return 1;
}
stock TGLShutdown()
{
    if(TGLTimer){KillTimer(TGLTimer);TGLTimer=0;}
    for(new slot=1;slot<TGL_SLOTS;slot++)if(TGLJob[slot][TGL_ACTIVE])TGLClearSlot(slot,true);
    TGLReady=false;TGLConfigured=false;if(TGLDatabase){mysql_close(TGLDatabase);TGLDatabase=0;}
    for(new i=0;i<65;i++){TGLServiceKey[i]=0;TGLLookupKey[i]=0;}return 1;
}
