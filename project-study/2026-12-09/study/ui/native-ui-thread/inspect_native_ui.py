"""Read exact MP/Game JNI and snapshot symbols/bodies; no native execution.

ELFs are read-only mmap of existing exact files, freshly SHA-bound to ZIP payloads.
ARM32 raw data reads never clear bit0; Thumb normalization is code-only.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,mmap,re,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=load('native_ui_bootstrap',OUT.parent/'bootstrap/inspect_bootstrap.py')
a32=load('native_ui_thumb',OUT.parent/'bootstrap/inspect_bootstrap_arm32.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def stream(f):
 h=hashlib.sha256()
 for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def pin(path):
 with path.open('rb')as f:h=stream(f)
 return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'sha256':h}
def rawbytes(e,address,size):
 for section in e.sections:
  if section['type']!=8 and section['address']<=address and address+size<=section['address']+section['size']:
   at=section['offset']+address-section['address'];return bytes(e.data[at:at+size])
 raise ValueError(('Not raw file-backed',hex(address),size))
def wanted(name):
 return any(s in name for s in('CJavaWrapper','EntitySnaps','EntitySnap','Snapshot','SnapShot','GUIManager','AttachCurrentThread','DetachCurrentThread','GetEnv','JNI_OnLoad'))
def main():
 prior64=json.loads((OUT.parent/'bootstrap/bootstrap-inventory.json').read_text('utf8'))['libraries']
 prior32=json.loads((OUT.parent/'bootstrap/bootstrap-arm32.json').read_text('utf8'))['libraries']
 report={'schema':'rrp-current-native-ui-thread-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'APK':'outputs/RUSSIA-RP-2.4.3.apk','productModified':False,'GameExecuted':False,'libraries':{}}
 with zipfile.ZipFile(W/report['APK'])as z:
  for abi,old in(('arm64-v8a',prior64),('armeabi-v7a',prior32)):
   for lib in('libmultiplayer.so','libGame.so'):
    member='lib/'+abi+'/'+lib
    with z.open(member)as f:actual=stream(f)
    path=W/old[lib]['matchingExistingELF']['path'];p=pin(path);assert actual==p['sha256']
    with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
     e=b.m.ELF(mm);symbols=[s for s in e.symbols if s['section']and wanted(s['name'])]
     bodies={}
     for sym in symbols:
      if sym['type']!=2 or not 0<sym['size']<=25000:continue
      addr=sym['address']&~1 if e.bits==32 else sym['address'];code=rawbytes(e,addr,sym['size'])
      ins=b.m.disassemble(e,sym)if e.bits==64 else a32.cfg_disassemble(e,sym)
      bodies[sym['name']]={'symbol':sym,'codeSHA256':sha(code),'instructions':ins}
     strings=[]
     for needle in(b'EntitySnaps',b'setToImageView',b'GUIManager',b'receiveUiPacket',b'AttachCurrentThread',b'DetachCurrentThread'):
      pos=0
      while True:
       at=mm.find(needle,pos)
       if at<0:break
       pos=at+1;start=mm.rfind(b'\0',max(0,at-160),at)+1;end=mm.find(b'\0',at,at+512)
       if end<0:continue
       va=next((sec['address']+start-sec['offset']for sec in e.sections if sec['type']!=8 and sec['offset']<=start<sec['offset']+sec['size']),None)
       row={'offset':start,'VA':va,'text':mm[start:end].decode('ascii','replace')}
       if row not in strings:strings.append(row)
    report['libraries'][abi+'/'+lib]={'APKMember':member,'actualAPKPayloadSHA256':actual,'matchingExistingELF':p,'symbols':symbols,'bodies':bodies,'selectedStrings':strings}
    print(json.dumps({'abi':abi,'lib':lib,'symbols':len(symbols),'bodies':len(bodies),'SHA256':actual}))
 report['readerPins']=[pin(Path(b.m.__file__)),pin(Path(a32.__file__)),pin(Path(__file__))]
 report['limits']=['Current exact symbols and bounded static instruction bodies; actual JNI/runtime/thread scheduling is not executed.',
                   'Raw section data reads preserve odd ARM32 addresses. Thumb CFG reader follows only bounded direct branch edges; indirect targets not guessed.',
                   'No donor build/runtime scripts, native hooks, installations, AVD or production mutation.']
 (OUT/'native-ui-inventory.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 index={k:{'SHA256':v['actualAPKPayloadSHA256'],'symbols':v['symbols'],'strings':v['selectedStrings']}for k,v in report['libraries'].items()}
 (OUT/'native-ui-symbol-index.json').write_text(json.dumps(index,indent=2,ensure_ascii=True)+'\n','utf8')
if __name__=='__main__':main()
