from pathlib import Path
import hashlib,hmac,json,re,shutil,socket,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def array(b):return '{'+','.join(map(str,b or b'\0'))+'}'
def main():
 stage=R/'sha-qa';stage.mkdir(exist_ok=True)
 official=W/'work/crmp-mobile-rebase-20261206/runtime/official/open.mp-win-x86/Server'
 binary=official/'omp-server.exe';assert sha(binary)=='26b2c8a76fd1a7cf0177c0446fd425cebaa3322543e1d0c724a47f8d9a944097'
 for folder in('components','gamemodes','scriptfiles','plugins'):(stage/folder).mkdir(exist_ok=True)
 shutil.copy2(binary,stage/'omp-server.exe')
 for p in (official/'components').glob('*.dll'):shutil.copy2(p,stage/'components'/p.name)
 cfg=json.loads((official/'config.json').read_text('utf8'));cfg.update(announce=False,enable_query=False,max_players=1,max_bots=0,name='RRP isolated SHA256 vectors')
 cfg['network'].update(bind='127.0.0.1',port=58408,use_lan_mode=True,allow_037_clients=True,use_omp_encryption=False)
 cfg['pawn'].update(main_scripts=['sha 1'],side_scripts=[],legacy_plugins=[]);cfg['rcon'].update(enable=False,password='fixture-local-only-no-access')
 cfg['artwork'].update(enable=False,web_server_bind='127.0.0.1');cfg['logging'].update(log_chat=False,log_queries=False,log_cookies=False,file='runtime.log')
 (stage/'config.json').write_text(json.dumps(cfg,indent=2))
 cases=[]
 for i,b in enumerate((b'',b'abc',b'a'*55,b'a'*56,b'a'*63,b'a'*64,b'a'*65,bytes(range(256)),b'a'*768)):
  cases.append(f'{{new a[]={array(b)},d[32],out[65];QA(TGL_SHA256Bytes(a,{len(b)},d),"sha-call-{i}");TGL_DigestHex(d,out);QA(!strcmp(out,"{hashlib.sha256(b).hexdigest()}"),"sha-value-{i}");}}')
 for i,(key,message) in enumerate(((b'\x0b'*20,b'Hi There'),(b'Jefe',b'what do ya want for nothing?'),(b'\xaa'*20,b'\xdd'*50),(bytes(range(1,26)),b'\xcd'*50),(b'\xaa'*131,b'Test Using Larger Than Block-Size Key - Hash Key First'),(b'',b''),(b'0123456789abcdef'*4,b'RRP-LINK-CODE-1|moscow|000012'),(b'k'*64,bytes(range(256))))):
  cases.append(f'{{new key[]={array(key)},m[]={array(message)},out[65];QA(TGL_HMACBytes(key,{len(key)},m,{len(message)},out),"hmac-call-{i}");QA(!strcmp(out,"{hmac.new(key,message,hashlib.sha256).hexdigest()}"),"hmac-value-{i}");}}')
 source='''#include <a_samp>
#include "tgl_sha256.inc"
new total,failed;
main(){}
stock QA(bool:ok,const label[]){total++;if(!ok){failed++;printf("TGL_SHA_FAIL %s",label);}return 1;}
forward Quit();public Quit(){SendRconCommand("exit");return 1;}
public OnGameModeInit(){
'''+ '\n'.join(cases)+'''
new bad[]={256},out[65],d[32];QA(!TGL_SHA256Bytes(bad,1,d),"invalid-byte");
QA(!TGL_SHA256Bytes(bad,-1,d),"negative-size");QA(!TGL_SHA256Bytes(bad,769,d),"over-size");
QA(!TGL_HMACBytes(bad,1,bad,0,out),"invalid-key-byte");
QA(!TGL_HMACBytes(bad,0,bad,705,out),"over-message-size");
QA(TGL_EqualMAC("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"),"equal-mac");
QA(!TGL_EqualMAC("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab"),"different-mac");
QA(!TGL_EqualMAC("bad","bad"),"malformed-mac");
printf("TGL_SHA_QA total=%d failed=%d",total,failed);SetTimer("Quit",50,false);return 1;}
'''
 (stage/'gamemodes/sha.pwn').write_text(source,encoding='ascii');shutil.copy2(R/'tgl_sha256.inc',stage/'gamemodes/tgl_sha256.inc')
 compiler=W/'work/compiler/pawnc-3.10.10-windows/bin/pawncc.exe'
 p=subprocess.run([str(compiler),str(stage/'gamemodes/sha.pwn'),'-i'+str(W/'work/server-new/pawno/include'),'-i'+str(stage/'gamemodes'),'-O1','-d2','-S4096','-o'+str(stage/'gamemodes/sha.amx')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 (stage/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'compile.log'
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as s:s.bind(('127.0.0.1',58408))
 p=subprocess.Popen([str(stage/'omp-server.exe')],cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 try:out=p.communicate(timeout=20)[0]
 except subprocess.TimeoutExpired:p.kill();out=p.communicate()[0];raise RuntimeError('Owned SHA fixture timed out')
 (stage/'process.log').write_bytes(out);m=re.search(rb'TGL_SHA_QA total=(\d+) failed=(\d+)',out);assert m,'no result';assert int(m[2])==0 and p.returncode==0
 report={'schema':'rrp-telegram-actual-pawn-crypto-vectors-v1','passed':True,'checks':int(m[1]),'failed':int(m[2]),'sourceSHA256':sha(R/'tgl_sha256.inc'),'compilerSHA256':sha(compiler),'runtimeSHA256':sha(binary),'runtimePort':58408,'runtimeBind':'127.0.0.1','runtimeStopped':True,'AMX_SHA256':sha(stage/'gamemodes/sha.amx'),'fixtureSHA256':sha(stage/'gamemodes/sha.pwn'),'reference':'Python hashlib.sha256 and hmac.sha256 (RFC4231 vectors and binary boundaries)','databaseUsed':False,'liveServerTouched':False,'newNativeDependency':False}
 (R/'crypto-vector-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
