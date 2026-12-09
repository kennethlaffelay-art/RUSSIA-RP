"""Read-only APK/DEX/ELF inventory. No APK copy, native loading or Android launch."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
axml=load('ui_study_axml',W/'work/unified-launch-20261206/client/backend/axml.py')
dex=load('ui_study_dex',W/'work/unified-launch-20261206/client/backend/dex.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 p=Path(p);b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 apk=W/'outputs/RUSSIA-RP-2.4.3.apk';report=W/'work/engine-late-20261208/build/game/243-full-build-report.json';build=json.loads(report.read_text('utf8'))
 assert build['apkSHA256']=='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae' and apk.stat().st_size==build['apkBytes']
 result={'schema':'rrp-morning-ui-readonly-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APKExpectedSHA256':build['apkSHA256'],'APKBodyRehashed':False,'buildReport':bind(report),'actualAndroidLaunch':False,'scope':'Manifest/DEX metadata and ELF program headers; no execution or full APK memory buffer.','sources':{'axml':bind(axml.__file__),'dex':bind(dex.__file__),'inspector':bind(__file__)}}
 with zipfile.ZipFile(apk)as z:
  raw=z.read('AndroidManifest.xml');assert sha(raw)==build['modifiedEntries']['AndroidManifest.xml']['sha256'];xml=axml.Manifest(raw)
  events=[{'index':i,'tag':e['tag'],'attributes':{a['name']:a['value']for a in e['attributes']}}for i,e in xml.events()]
  result['manifest']={'sha256':sha(raw),'events':events}
  result['DEX']=[];result['nativeELF']=[]
  for info in z.infolist():
   if re.fullmatch(r'classes\d*\.dex',info.filename):
    assert info.file_size<=32*1024**2
    body=z.read(info);d=dex.Dex(body);selected=[];jni=[];gui=[]
    for c in d.classes:
     name=c['name']
     if c['methods'] and any(t in name for t in('/Game;','/Multiplayer;','/GameActivity;','/LauncherActivity;','/RenderGameActivity;','/NativeRenderer;','/ShadowBridge;','/BackendBridge;','/GameLaunch;')):
      methods=[]
      for m in c['methods']:
       row={k:m[k]for k in('name','prototype','access')}
       if m['name']in('onCreate','onResume','onPause','onDestroy','onTouchEvent','launchGame','load','loadAndInstall','<clinit>'):
        row['references']=d.references(m)
       methods.append(row)
      selected.append({'class':name,'super':c['super'],'source':c['source'],'methods':methods})
     for m in c['methods']:
      if m['access']&0x100:jni.append({k:m[k]for k in('class','name','prototype','access')})
     if any(t in name.lower()for t in('/gui/','/gamegui/','/game/ui/','/russiarp/bridge/')):gui.append(name)
    result['DEX'].append({'entry':info.filename,'bytes':len(body),'sha256':sha(body),'classCount':len(d.classes),'selectedClasses':selected,'nativeMethods':jni,'GUIClassNames':gui})
    del d,body
   if info.filename.startswith('lib/')and info.filename.endswith('.so'):
    with z.open(info)as f:
     header=f.read(64);assert header[:4]==b'\x7fELF'and header[5]==1
     is64=header[4]==2
     phoff=struct.unpack_from('<Q'if is64 else'<I',header,32 if is64 else 28)[0]
     entsize,count=struct.unpack_from('<HH',header,54 if is64 else 42)
     assert 0<count<128 and phoff+entsize*count<=1024**2
     f.seek(phoff);table=f.read(entsize*count);loads=[]
     for n in range(count):
      row=struct.unpack_from('<IIQQQQQQ'if is64 else'<IIIIIIII',table,n*entsize)
      if row[0]==1:
       offset,vaddr,filesz,memsz,align=(row[2],row[3],row[5],row[6],row[7])if is64 else(row[1],row[2],row[4],row[5],row[7])
       loads.append({'offset':offset,'virtualAddress':vaddr,'fileBytes':filesz,'memoryBytes':memsz,'alignment':align})
    result['nativeELF'].append({'entry':info.filename,'bytes':info.file_size,'compressed':info.compress_type,'ELFClass':header[4],'machine':struct.unpack_from('<H',header,18)[0],'loadSegments':loads,'allLOADAlignAtLeast16KiB':bool(loads)and all(r['alignment']>=16384 for r in loads)})
 result['limits']=['Expected APK full hash is inherited from the immutable verified release report; this pass rechecks only manifest/DEX bytes and native ELF program headers.','DEX references are parsed instruction metadata, not evidence of runtime callback order, JNI resolution or thread ownership.','LOAD p_align measurement alone does not establish a successful launch on a 16KiB Android device.']
 OUT.mkdir(parents=True,exist_ok=True);target=OUT/'apk-inventory.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'reportSHA256':sha(target.read_bytes()),'DEX':len(result['DEX']),'nativeSO':len(result['nativeELF']),'legacyNon16KiB':[r['entry']for r in result['nativeELF']if not r['allLOADAlignAtLeast16KiB']]}),flush=True)
if __name__=='__main__':main()
