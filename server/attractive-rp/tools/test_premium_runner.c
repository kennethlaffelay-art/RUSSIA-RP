/* Offline R39 boundary adapter. Executes actual Pawn core SQL on scratch InnoDB. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <mysql.h>
#include "amx.h"
#include "amxaux.h"

extern const AMX_NATIVE_INFO console_Natives[];
extern const AMX_NATIVE_INFO core_Natives[];
extern const AMX_NATIVE_INFO string_Natives[];
static MYSQL *db;
static MYSQL_RES *cache;
static const char *socket_path;
static int cache_id, cache_valid, db_errno, affected, warnings;
static int cases, assertions, failed, queries, faults, mode, fail_rollback, fail_proof;
static int connected[4] = {1,1,1,1}, rcon[4] = {1,0,0,0};

static void die(const char *text) { fprintf(stderr, "HARNESS_ERROR %s\n", text); exit(2); }
static cell *address(AMX *amx, cell offset) {
    cell *p = NULL; if(amx_GetAddr(amx, offset, &p)) die("Invalid AMX address"); return p;
}
static void text_arg(AMX *amx, cell offset, char *out, size_t cap) {
    if(amx_GetString(out,address(amx,offset),0,cap)) die("Invalid AMX string");
}
static void clear_cache(void) {
    if(cache) mysql_free_result(cache); cache=NULL; cache_valid=0;
}
static void connect_scratch(void) {
    db=mysql_init(NULL); if(!db) die("mysql_init");
    if(!mysql_real_connect(db,NULL,"root",NULL,"rrp_premium_test",0,socket_path,0)) die(mysql_error(db));
    if(mysql_set_character_set(db,"utf8mb4")) die(mysql_error(db));
    if(mysql_query(db,"SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION'")) die(mysql_error(db));
}
static void reconnect_scratch(void) {
    clear_cache(); mysql_close(db); connect_scratch(); faults++;
}
static int run_query(const char *sql) {
    clear_cache();
    if(mysql_real_query(db,sql,strlen(sql))) { db_errno=mysql_errno(db); return 0; }
    cache=mysql_store_result(db); db_errno=mysql_errno(db);
    if(db_errno) return 0;
    affected=(int)mysql_affected_rows(db); warnings=(int)mysql_warning_count(db);
    cache_valid=1; cache_id++; return cache_id;
}
static void fake_failure(void) { clear_cache(); db_errno=2013; warnings=0; affected=0; faults++; }
static int has(const char *text,const char *part) { return strstr(text,part)!=NULL; }
static int starts(const char *text,const char *prefix) { return strncmp(text,prefix,strlen(prefix))==0; }
static cell n_query(AMX *amx,const cell *p) {
    char sql[8192]; text_arg(amx,p[2],sql,sizeof sql); queries++;
    if(fail_rollback && !strcmp(sql,"ROLLBACK")) { fail_rollback=0; fake_failure(); return 0; }
    if(fail_proof && starts(sql,"SELECT") && has(sql,"FROM rrp_premium_ledger")) {
        fail_proof=0; fake_failure(); return 0;
    }
    if((mode==1 && starts(sql,"UPDATE rrp_premium SET")) ||
       (mode==4 && starts(sql,"INSERT INTO rrp_premium_ledger")) ||
       (mode==2 && !strcmp(sql,"COMMIT"))) { mode=0; fake_failure(); return 0; }
    int result=run_query(sql);
    if(!result) return 0;
    if((mode==3 || mode==6 || mode==8) && !strcmp(sql,"COMMIT")) {
        fail_rollback=mode==6; fail_proof=mode==8; mode=0; fake_failure(); return 0;
    }
    if(mode==5 && starts(sql,"SELECT") && has(sql,"FROM rrp_premium WHERE") && has(sql,"FOR UPDATE")) {
        mode=0; clear_cache(); db_errno=0; faults++; return 0;
    }
    if(mode==7 && starts(sql,"UPDATE rrp_premium SET")) { mode=0; warnings=1; faults++; }
    if((mode==9 && starts(sql,"UPDATE rrp_premium SET")) ||
       (mode==10 && starts(sql,"INSERT INTO rrp_premium_ledger")) ||
       (mode==11 && !strcmp(sql,"START TRANSACTION"))) {
        int saved_affected=affected; mode=0; reconnect_scratch();
        affected=saved_affected; warnings=0; db_errno=0; cache_valid=1; cache_id++;
        return cache_id;
    }
    return result;
}
static char *field_value(int row,const char *name) {
    if(!cache_valid || !cache || row<0 || (my_ulonglong)row>=mysql_num_rows(cache)) return NULL;
    unsigned n=mysql_num_fields(cache); MYSQL_FIELD *fields=mysql_fetch_fields(cache);
    mysql_data_seek(cache,(my_ulonglong)row); MYSQL_ROW values=mysql_fetch_row(cache);
    for(unsigned i=0;i<n;i++) if(!strcmp(fields[i].name,name)) return values?values[i]:NULL;
    return NULL;
}
static cell n_errno(AMX *a,const cell *p) { (void)a;(void)p;return db_errno; }
static cell n_valid(AMX *a,const cell *p) { (void)a;return cache_valid && p[1]==cache_id; }
static cell n_delete(AMX *a,const cell *p) { (void)a;if(p[1]==cache_id)clear_cache();return 1; }
static cell n_rows(AMX *a,const cell *p) { (void)a;(void)p;return cache_valid&&cache?(cell)mysql_num_rows(cache):0; }
static cell n_affected(AMX *a,const cell *p) { (void)a;(void)p;return affected; }
static cell n_warnings(AMX *a,const cell *p) { (void)a;(void)p;return warnings; }
static cell n_field_int(AMX *a,const cell *p) {
    char name[128];text_arg(a,p[2],name,sizeof name);char *v=field_value(p[1],name);return v?(cell)strtol(v,NULL,10):0;
}
static cell n_field(AMX *a,const cell *p) {
    char name[128];text_arg(a,p[2],name,sizeof name);char *v=field_value(p[1],name);
    amx_SetString(address(a,p[3]),v?v:"",0,0,(size_t)p[5]);return v?strlen(v):0;
}
static cell format_native(AMX *a,const cell *p,int sql_mode) {
    char fmt[4096], out[8192], part[8192]; size_t used=0;
    int dest=sql_mode?2:1, capacity=sql_mode?3:2, format=sql_mode?4:3;
    int arg=format+1,count=p[0]/sizeof(cell);
    text_arg(a,p[format],fmt,sizeof fmt);
    for(size_t i=0;fmt[i];i++) {
        if(fmt[i]!='%') {if(used+1>=sizeof out)die("Format overflow");out[used++]=fmt[i];continue;}
        char spec=fmt[++i];
        if(spec=='%') {out[used++]='%';continue;}
        if(arg>count)die("Format argument missing");
        if(spec=='d') snprintf(part,sizeof part,"%d",(int)*address(a,p[arg]));
        else if(spec=='s' || (spec=='e' && sql_mode)) {
            char raw[4096];text_arg(a,p[arg],raw,sizeof raw);
            if(spec=='e') mysql_real_escape_string(db,part,raw,strlen(raw));
            else snprintf(part,sizeof part,"%s",raw);
        } else die("Unsupported format in actual core");
        arg++;size_t n=strlen(part);if(used+n>=sizeof out)die("Format overflow");
        memcpy(out+used,part,n);used+=n;
    }
    out[used]=0;
    if(p[capacity]<1 || used>=(size_t)p[capacity])die("Actual core query truncated");
    amx_SetString(address(a,p[dest]),out,0,0,(size_t)p[capacity]);return (cell)used;
}
static cell n_format(AMX *a,const cell *p) {return format_native(a,p,0);}
static cell n_mysql_format(AMX *a,const cell *p) {return format_native(a,p,1);}
static cell n_connected(AMX *a,const cell *p) {(void)a;return p[1]>=0&&p[1]<4&&connected[p[1]];}
static cell n_admin(AMX *a,const cell *p) {(void)a;return p[1]>=0&&p[1]<4&&rcon[p[1]];}
static cell n_time(AMX *a,const cell *p) {(void)a;(void)p;return 1796515200;}
static cell n_player(AMX *a,const cell *p) {(void)a;if(p[1]>=0&&p[1]<4){connected[p[1]]=p[2];rcon[p[1]]=p[3];}return 1;}
static cell n_case(AMX *a,const cell *p) {char label[250];text_arg(a,p[1],label,sizeof label);printf("CASE %s\n",label);cases++;return 1;}
static cell check(int condition,const char *label) {
    assertions++;if(!condition){failed++;printf("FAIL %s\n",label);}return condition;
}
static cell n_check(AMX *a,const cell *p) {char label[500];text_arg(a,p[2],label,sizeof label);return check(p[1]!=0,label);}
static cell n_sql(AMX *a,const cell *p) {
    char sql[8192];text_arg(a,p[1],sql,sizeof sql);
    if(!run_query(sql)){fprintf(stderr,"HARNESS_SQL_ERROR %u %s\n",mysql_errno(db),mysql_error(db));exit(2);}clear_cache();return 1;
}
static cell n_scalar(AMX *a,const cell *p) {
    char sql[8192],label[500];text_arg(a,p[1],sql,sizeof sql);text_arg(a,p[3],label,sizeof label);
    if(!run_query(sql))die(mysql_error(db));
    MYSQL_ROW row=cache?mysql_fetch_row(cache):NULL;
    long long value=row&&row[0]?strtoll(row[0],NULL,10):LLONG_MIN;
    clear_cache();return check(value==(long long)p[2],label);
}
static cell n_fault(AMX *a,const cell *p) {(void)a;mode=p[1];fail_rollback=fail_proof=0;return 1;}
static cell n_count(AMX *a,const cell *p) {(void)a;(void)p;return queries;}
static cell n_failed(AMX *a,const cell *p) {(void)a;(void)p;return failed;}
static const AMX_NATIVE_INFO test_natives[]={
    {"mysql_query",n_query},{"mysql_errno",n_errno},{"mysql_format",n_mysql_format},
    {"cache_is_valid",n_valid},{"cache_delete",n_delete},{"cache_get_row_count",n_rows},
    {"cache_affected_rows",n_affected},{"cache_warning_count",n_warnings},
    {"cache_get_field_content_int",n_field_int},{"cache_get_field_content",n_field},
    {"format",n_format},{"IsPlayerConnected",n_connected},{"IsPlayerAdmin",n_admin},{"gettime",n_time},
    {"TestPlayer",n_player},{"TestCase",n_case},{"Check",n_check},{"TestSQL",n_sql},
    {"TestScalar",n_scalar},{"TestFault",n_fault},{"TestQueryCount",n_count},{"TestFailures",n_failed},
    {NULL,NULL}
};
int main(int argc,char **argv) {
    if(argc!=3)die("Usage: test_premium_runner fixture.amx scratch.sock");
    socket_path=argv[2];if(strncmp(socket_path,"/workspace/tooling/mariadb/",27))die("Scratch socket path required");
    connect_scratch();
    AMX amx;cell result=0;int error=aux_LoadProgram(&amx,argv[1],NULL);if(error)die(aux_StrError(error));
    amx_Register(&amx,console_Natives,-1);amx_Register(&amx,core_Natives,-1);amx_Register(&amx,string_Natives,-1);
    error=amx_Register(&amx,test_natives,-1);if(error)die(aux_StrError(error));
    error=amx_Exec(&amx,&result,AMX_EXEC_MAIN);
    if(error){fprintf(stderr,"AMX_ERROR %d %s\n",error,aux_StrError(error));failed++;}
    printf("TEST_RESULT {\"cases\":%d,\"assertions\":%d,\"failed\":%d,\"core_queries\":%d,\"faults\":%d}\n",cases,assertions,failed,queries,faults);
    aux_FreeProgram(&amx);clear_cache();mysql_close(db);return failed||result||error?1:0;
}
