"""Own loopback-only MariaDB fixture; refuses all DDL until @@datadir matches."""
from pathlib import Path
import datetime,hashlib,ipaddress,json,os,socket,subprocess,sys,tempfile,time,xml.etree.ElementTree as ET
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
R=Path(__file__).resolve().parent;W=R.parents[1]
B=W/'work/crmp-mobile-rebase-20261206/runtime/official/mariadb-10.11.14-winx64/mariadb-10.11.14-winx64'
def req(v,why):
 if not v:raise ValueError(why)
def run(argv,log,stdin=None):
 p=subprocess.run(list(map(str,argv)),input=stdin,capture_output=True,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW);log.write_bytes(p.stdout+p.stderr);req(p.returncode==0,'Fixture command failed: '+str(log));return p.stdout
def main():
 tracked=[R/'test_local_sql.py',R/'test_local_sql.mjs']+list((R/'backend').glob('*.mjs'))
 pins={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in tracked}
 stage=Path(tempfile.mkdtemp(prefix='local-sql-qa-',dir=R));data=stage/'data'
 with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 ca_key=rsa.generate_private_key(public_exponent=65537,key_size=2048);server_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
 now=datetime.datetime.now(datetime.timezone.utc);ca_name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'RRP disposable local fixture CA')])
 ca=x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=2)).add_extension(x509.BasicConstraints(ca=True,path_length=0),True).sign(ca_key,hashes.SHA256())
 server=x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'localhost')])).issuer_name(ca_name).public_key(server_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=2)).add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost'),x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),False).sign(ca_key,hashes.SHA256())
 (stage/'ca.pem').write_bytes(ca.public_bytes(serialization.Encoding.PEM));(stage/'server.pem').write_bytes(server.public_bytes(serialization.Encoding.PEM));(stage/'server-key.pem').write_bytes(server_key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.TraditionalOpenSSL,serialization.NoEncryption()))
 run([B/'bin/mariadb-install-db.exe','--datadir='+str(data),'--port='+str(port),'--password=Fixture_root_only','--silent'],stage/'initialize.log')
 profile=stage/'root.cnf';profile.write_text('[client]\nuser=root\npassword=Fixture_root_only\n',encoding='utf8')
 args=[B/'bin/mariadbd.exe','--no-defaults','--basedir='+str(B),'--datadir='+str(data),'--bind-address=127.0.0.1','--port='+str(port),'--skip-name-resolve','--skip-log-bin','--innodb-buffer-pool-size=32M','--innodb-log-file-size=16M','--aria-pagecache-buffer-size=8M','--ssl-ca='+str(stage/'ca.pem'),'--ssl-cert='+str(stage/'server.pem'),'--ssl-key='+str(stage/'server-key.pem'),'--console']
 log=(stage/'server.log').open('wb');proc=subprocess.Popen(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 report={'productionDatabaseTouched':False,'port':port,'datadir':str(data),'ownedPID':proc.pid}
 try:
  deadline=time.monotonic()+35
  while time.monotonic()<deadline:
   req(proc.poll()is None,'Owned SQL process exited; inspect '+str(stage/'server.log'))
   try:
    with socket.create_connection(('127.0.0.1',port),timeout=.5):break
   except OSError:time.sleep(.25)
  client=[B/'bin/mariadb.exe','--defaults-extra-file='+str(profile),'--protocol=tcp','--host=127.0.0.1','--port='+str(port),'--ssl','--ssl-ca='+str(stage/'ca.pem'),'--ssl-verify-server-cert','--default-character-set=utf8mb4']
  raw=run(client+['--xml','--execute','SELECT @@datadir AS datadir,@@port AS port'],stage/'identity.log');row=ET.fromstring(raw).find('row');values={f.attrib['name']:f.text for f in row.findall('field')}
  req(Path(values['datadir']).resolve()==data.resolve()and int(values['port'])==port,'Refusing DDL against unowned SQL server')
  schema=(W/'work/miniapp-crmp-20261207/schema-miniapp.sql').read_text('utf8');bridge=(R/'backend/bridge-schema.sql').read_text('utf8')
  grants=(W/'work/miniapp-crmp-20261207/READ-ONLY-GRANTS.sql.example').read_text('utf8').replace('__GAME_DATABASE__','fixture_game').replace("@'72.56.109.163'","@'127.0.0.1'")
  sql="CREATE DATABASE fixture_game; USE fixture_game;\n"+schema+"\nCREATE DATABASE fixture_bridge; USE fixture_bridge;\n"+bridge+"\nCREATE USER 'rrp_miniapp_ro'@'127.0.0.1' IDENTIFIED BY 'Fixture_readonly_only' REQUIRE SSL;\n"+grants+"\nCREATE USER 'rrp_game_linker'@'127.0.0.1' IDENTIFIED BY 'Fixture_game_only';\nCREATE USER 'rrp_api_linker'@'127.0.0.1' IDENTIFIED BY 'Fixture_api_only' REQUIRE SSL;\nGRANT INSERT ON fixture_bridge.miniapp_game_requests TO 'rrp_game_linker'@'127.0.0.1';\nGRANT SELECT ON fixture_bridge.miniapp_game_responses TO 'rrp_game_linker'@'127.0.0.1';\nGRANT SELECT,DELETE ON fixture_bridge.miniapp_game_requests TO 'rrp_api_linker'@'127.0.0.1';\nGRANT SELECT,INSERT,DELETE ON fixture_bridge.miniapp_game_responses TO 'rrp_api_linker'@'127.0.0.1';\nUSE fixture_game; SET SESSION sql_mode='NO_ENGINE_SUBSTITUTION'; INSERT INTO accounts(id,name,level,exp,money,bank,rub,donate_current,premium_date) VALUES(101,'Fixture_User',5,9,100,200,7,10,0);\n"
  run(client,stage/'schema-grants.log',sql.encode('utf8'))
  fixture={'ownedLocalFixture':True,'port':port,'ca':str(stage/'ca.pem'),'datadir':str(data),'rootConfigFile':str(profile),'result':str(stage/'node-result.json')};(stage/'fixture.json').write_text(json.dumps(fixture))
  node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe';run([node,R/'test_local_sql.mjs',stage/'fixture.json'],stage/'node.log')
  assert pins=={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in tracked},'Source changed during SQL verification'
  report.update(status='passed',nodeResult=json.loads((stage/'node-result.json').read_text('utf8')),fixtureDirectory=str(stage),sourceSHA256=pins,sourceHeldUnchangedDuringTest=True)
  if '--native-probe'in sys.argv:
   nativeProbe=R/'game/native-transport-qa/run.py';req(nativeProbe.is_file(),'Native transport probe missing')
   run([sys.executable,nativeProbe,stage/'fixture.json'],stage/'native-transport.log')
   report['nativeTransportProbeCompleted']=True
 finally:
  if proc.poll()is None:proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
  log.close();report['ownedSQLProcessStopped']=proc.poll()is not None
  (R/'local-sql-verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
