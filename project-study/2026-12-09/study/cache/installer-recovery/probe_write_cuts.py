"""Run only the existing owned BackendBridge.writeVerified classfile on tiny data.

No donor scripts, Android framework, HTTP, JNI or cache prepare call. Existing
source/classfile/DEX receipts bind the tested helper to the current APK. Ordinary
IOException/interrupt and one killed child JVM are distinct, explicitly scoped.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,queue,shutil,subprocess,threading
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
def main():
 target=OUT/'host-write-fixtures';target.mkdir(exist_ok=True)
 assert target.resolve().is_relative_to(OUT.resolve())
 java=target/'java';classes=target/'classes';data=target/'data'
 for folder in(java,classes,data):folder.mkdir(exist_ok=True)
 requireEmpty=list(data.iterdir());assert not requireEmpty,'Fixture root must be fresh; no old data is deleted.'
 receipt=json.loads((W/'work/engine-upgrade-20261208/assets/client-patch/cachegate-patch-report.json').read_text('utf8'))
 src=W/'work/engine-upgrade-20261208/assets/client-patch/classes/com/russiarp/unified'
 copied=[]
 for name in('BackendBridge.class','BackendBridge$LimitedInputStream.class','CacheGate$Progress.class'):
  path=src/name;raw=path.read_bytes();assert sha(raw)==receipt['baselineClassfilePins']['com/russiarp/unified/'+name]
  dest=classes/'com/russiarp/unified'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);copied.append(pin(path))
 stubs={'android/content/Context.java':'package android.content; public class Context {}',
        'android/app/Activity.java':'package android.app; public class Activity extends android.content.Context {}',
        'android/content/Intent.java':'package android.content; public class Intent {}'}
 for name,text in stubs.items():
  path=java/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text+'\n','utf8')
 sdk=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
 jar=W/'work/unified-launch-20261206/cache/java-qa/json-20240303.jar';classpath=str(classes)+os.pathsep+str(jar)
 common={'capture_output':True,'creationflags':subprocess.CREATE_NO_WINDOW,'timeout':20}
 p=subprocess.run([sdk['javac'],'-encoding','UTF-8','-source','8','-target','8','-cp',classpath,'-d',str(classes),
                   *map(str,java.rglob('*.java')),str(OUT/'WriteCutProbe.java')],**common)
 (target/'javac.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'Host harness compile failed; see owned log.'
 cmd=[sdk['java'],'-Xms8m','-Xmx64m','-Dfixture.root='+str(data),'-cp',classpath,'com.russiarp.installerstudy.WriteCutProbe']
 p=subprocess.run(cmd+['ordinary'],**common);(target/'ordinary.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'Owned ordinary cases failed; see log.'
 result=json.loads(p.stdout.decode('utf8').strip());assert result['passed']and len(result['cases'])==7
 # Kill only the child handle created here, after the helper has opened/written its
 # temporary. This demonstrates process death skips finally, not phone power loss.
 child=subprocess.Popen(cmd+['abrupt-child'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 mailbox=queue.Queue();line=b''
 threading.Thread(target=lambda:mailbox.put(child.stdout.readline()),daemon=True).start()
 try:
  line=mailbox.get(timeout=12);assert line.strip()==b'BLOCKED_AFTER_FIRST_WRITE',line
 finally:
  if child.poll()is None:child.kill()
 stdout,stderr=child.communicate(timeout=10);(target/'abrupt-child.log').write_bytes(line+stdout+stderr)
 folder=data/'abrupt-process';parts=list(folder.glob('rrp-*.part'))
 assert (folder/'target.bin').read_bytes()==b'owned-before'and len(parts)==1 and parts[0].read_bytes()==b'boun'
 report={'schema':'rrp-owned-backend-write-cut-host-fixtures-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,
         'sourceClassfiles':copied,'driver':pin(OUT/'WriteCutProbe.java'),'jsonJar':pin(jar),'runner':pin(Path(__file__)),
         'actualMethod':'BackendBridge.writeVerified(InputStream,File,long,String), existing pinned production classfile',
         'ordinaryCases':result['cases'],'abruptProcessCase':{'passed':True,'onlyOwnChildKilled':True,'priorTargetPreserved':True,
                   'orphanTemporaryBytes':parts[0].stat().st_size,'orphanTemporarySHA256':sha(parts[0].read_bytes()),'finallyExecuted':False},
         'totalCases':8,'actualAndroidExecuted':False,'networkUsed':False,'GameStarted':False,'externalRMLTOrPhoneWakeTouched':False,
         'limits':['Host JVM and Windows filesystem; Android types are inert resolution stubs, no methods called.',
                   'Only the byte-stream write helper executes; no CacheGate.prepare/recovery, stock HTTP/Range, materialize or launch call.',
                   'Killed JVM tests process death while blocking on an owned stream; not sudden power loss, FUSE durability or Android lifecycle.',
                   'The4-byte orphan is retained for review; this fixture does not establish automatic cleanup/resume of orphan parts.']}
 (OUT/'write-cut-fixtures.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'passed':True,'cases':8,'orphanBytes':4,'AndroidExecuted':False,'networkUsed':False}))
if __name__=='__main__':main()
