"""Installable side-by-side identity; preserve every donor DEX/native/resource byte."""
import copy,hashlib,json,pathlib,re,struct,subprocess,sys,os,zipfile
ROOT=pathlib.Path(__file__).resolve().parent;WS=ROOT.parents[1]
FROZEN=WS/'work/release-freeze-2.0.1-47c9af'
sys.path.insert(0,str(FROZEN/'client/backend'));from axml import Manifest,NO
sys.path.insert(0,str(FROZEN/'tools'));from assemble_public import raw_copy
BASE=WS/'outputs/releases/2.0.1/RUSSIA-RP-2.0.1.apk';BASE_SHA='47c9af43635d909aeb085b56c5e81e85ea42dfef2e317b30e066030313b392eb'
OLD='com.russiarp.moshud';NEW='com.russiarp.client'
SDK=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text())
PRIVATE=pathlib.Path(os.environ['USERPROFILE'])/'.codex/private/russia-rp-unified'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*a):
 p=subprocess.run(list(map(str,a)),capture_output=True,text=True,encoding='utf8',errors='replace')
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p.stdout+p.stderr
def edit_manifest(raw):
 m=Manifest(raw);events=list(m.events());changed=[]
 for i,e in events:
  b=bytearray(m.parts[i][3]);dirty=False
  for a in e['attributes']:
   value=a['value'];typ=a['type'];new=None
   if typ==3 and isinstance(value,str) and (value==OLD or value.startswith(OLD+'.')):new=value.replace(OLD,NEW,1)
   if e['tag']=='manifest' and a['name']=='versionName':new='2.0.2'
   if e['tag']=='manifest' and a['name']=='versionCode':new=83;typ=16
   if e['tag']=='application' and a['name']=='label':new='RUSSIA RP 2';typ=3
   attrs={x['name']:x['value'] for x in e['attributes']}
   if e['tag']=='activity' and attrs.get('name')=='com.russiarp.unified.LauncherActivity' and a['name']=='label':new='RUSSIA RP 2';typ=3
   if new is None:continue
   val=m.add_string(new) if typ==3 else new;off=a['offset']
   struct.pack_into('<I',b,off+8,val if typ==3 else NO);struct.pack_into('<HBBI',b,off+12,8,0,typ,val)
   changed.append({'tag':e['tag'],'attribute':a['name'],'before':value,'after':new});dirty=True
  if dirty:
   old=m.parts[i];m.parts[i]=(old[0],old[1],old[2],bytes(b))
 output=m.serialize();check=Manifest(output)
 if len(list(check.events()))!=len(events):raise ValueError('Manifest component count changed')
 for _,e in check.events():
  for a in e['attributes']:
   if a['type']==3 and isinstance(a['value'],str) and (a['value']==OLD or a['value'].startswith(OLD+'.')):raise ValueError('Old registered identity retained')
 return output,changed
def main():
 if sha(BASE)!=BASE_SHA:raise ValueError('Frozen base changed')
 ROOT.mkdir(exist_ok=True)
 with zipfile.ZipFile(BASE) as z,zipfile.ZipFile(ROOT/'unsigned.apk','w',allowZip64=False) as out:
  manifest,changes=edit_manifest(z.read('AndroidManifest.xml'))
  for e in z.infolist():
   if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',e.filename,re.I):continue
   if e.filename=='AndroidManifest.xml':
    info=copy.copy(e);info.compress_type=zipfile.ZIP_STORED;out.writestr(info,manifest)
   else:raw_copy(z,out,e)
 run(SDK['zipalign'],'-f','-P','16','4',ROOT/'unsigned.apk',ROOT/'aligned.apk')
 out=WS/'outputs/RUSSIA-RP-2.0.2.apk'
 run(SDK['java'],'-jar',SDK['apksigner_jar'],'sign','--ks',PRIVATE/'russia-rp-unified.p12','--ks-pass','file:'+str(PRIVATE/'keystore.pass'),'--out',out,ROOT/'aligned.apk')
 verification=run(SDK['java'],'-jar',SDK['apksigner_jar'],'verify','--verbose','--print-certs',out)
 if 'Verified using v2 scheme (APK Signature Scheme v2): true' not in verification:raise ValueError('Bad signature')
 run(SDK['zipalign'],'-c','-P','16','4',out)
 preserved=[]
 with zipfile.ZipFile(BASE) as original,zipfile.ZipFile(out) as result:
  for name in original.namelist():
   if name=='AndroidManifest.xml' or name not in result.namelist() or re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',name,re.I):continue
   h=hashlib.sha256(original.read(name)).hexdigest()
   if h!=hashlib.sha256(result.read(name)).hexdigest():raise ValueError('Backend byte changed: '+name)
   preserved.append({'path':name,'sha256':h})
 (ROOT/'signature-verification.txt').write_text(verification,encoding='utf8')
 report={'version':'2.0.2','versionCode':83,'package':NEW,'basePackage':OLD,'label':'RUSSIA RP 2','baseSHA256':BASE_SHA,'apkSHA256':sha(out),'apkBytes':out.stat().st_size,'manifestChanges':changes,'allDexNativeResourcesUnchanged':True,'preservedEntries':preserved,'sameSigningKeyAs201':True,'coexistenceRuntimeVerified':False}
 (ROOT/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in report.items()if k not in ['preservedEntries','manifestChanges']}))
if __name__=='__main__':main()
