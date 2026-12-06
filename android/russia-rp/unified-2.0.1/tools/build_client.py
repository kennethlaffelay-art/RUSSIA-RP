"""Compile an audited launcher overlay while preserving the original SA/CRMP ABI."""
import copy,hashlib,json,os,pathlib,re,secrets,struct,subprocess,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
WORKSPACE=ROOT.parents[1]
sys.path.insert(0,str(ROOT/'client/backend'))
from axml import Manifest,patch_launcher
BASE=WORKSPACE/'outputs/RUSSIA-RP-1.7.40.apk'
BASE_SHA='f341eb289a6086c0c4af4d8e01bc556ef4565bbee763273a8737ea1e882ceb1d'
PRIVATE=pathlib.Path(os.environ['USERPROFILE'])/'.codex/private/russia-rp-unified'
BUILD=ROOT/'client/build';BUILD.mkdir(parents=True,exist_ok=True)
SDK=json.loads((ROOT/'toolchain/toolchain.json').read_text())
VERSION=os.environ.get('RRP_CLIENT_VERSION','2.0.0')
VERSION_CODE=int(os.environ.get('RRP_CLIENT_VERSION_CODE','81'))
if not re.fullmatch(r'\d+\.\d+\.\d+',VERSION) or VERSION_CODE<1:raise ValueError('Invalid client version')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(*args,log=None):
 p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
 if log:(BUILD/log).write_text(p.stdout,encoding='utf-8')
 if p.returncode:raise RuntimeError('Tool failed: '+str(args[0])+'\n'+p.stdout)
 return p.stdout
def raw_copy(source,dest,entry):
 if entry.flag_bits&8:raise ValueError('Unsupported streaming ZIP')
 info=copy.copy(entry);source.fp.seek(entry.header_offset);header=source.fp.read(30)
 name,extra=struct.unpack_from('<HH',header,26);info.header_offset=dest.fp.tell();dest.fp.write(header)
 left=name+extra+entry.compress_size
 while left:
  b=source.fp.read(min(left,1024*1024))
  if not b:raise EOFError(entry.filename)
  dest.fp.write(b);left-=len(b)
 dest.start_dir=dest.fp.tell();dest.filelist.append(info);dest.NameToInfo[info.filename]=info;dest._didModify=True
def main():
 if sha(BASE)!=BASE_SHA:raise ValueError('Wrong pinned donor APK')
 classes=BUILD/'classes';dex=BUILD/'dex';classes.mkdir(exist_ok=True);dex.mkdir(exist_ok=True)
 sources=sorted((ROOT/'client/src/main/java').rglob('*.java'))
 required={'LauncherActivity.java','BackendBridge.java','CacheGate.java'}
 if not required.issubset({p.name for p in sources}):raise ValueError('Launcher sources incomplete')
 args=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',SDK['android_jar']+os.pathsep+SDK['core_lambda_stubs'],'-d',str(classes),*map(str,sources)]
 argfile=BUILD/'javac.args';argfile.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args),encoding='utf-8')
 run(SDK['javac'],'@'+str(argfile),log='javac.log')
 # All overlay classes and anonymous listeners go into one additional DEX.
 run(SDK['java'],'-cp',SDK['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26','--lib',SDK['android_jar'],'--output',dex,*sorted(classes.rglob('*.class')),log='d8.log')
 unsigned=BUILD/'unsigned.apk';aligned=BUILD/'aligned.apk';out=WORKSPACE/('outputs/RUSSIA-RP-'+VERSION+'.apk')
 from assemble_public import assemble
 added=assemble(BASE,WORKSPACE/'work/gap-assets/camper-defaults.zip',dex/'classes.dex',ROOT/'client/src/main/assets',unsigned,VERSION,VERSION_CODE)
 edits={'AndroidManifest.xml':True}
 run(SDK['zipalign'],'-f','-P','16','4',unsigned,aligned,log='zipalign.log')
 PRIVATE.mkdir(parents=True,exist_ok=True);key=PRIVATE/'russia-rp-unified.p12';password=PRIVATE/'keystore.pass'
 if not key.exists():
  if password.exists():raise ValueError('Refuse to replace an unexpected existing key password')
  password.write_text(secrets.token_urlsafe(48),encoding='ascii')
  run(SDK['keytool'],'-genkeypair','-alias','russia-rp-unified','-keyalg','RSA','-keysize','4096','-sigalg','SHA256withRSA','-validity','10000','-dname','CN=RUSSIA RP, O=RUSSIA RP, C=RU','-storetype','PKCS12','-keystore',key,'-storepass:file',password,'-keypass:file',password,log='key-created.log')
 if not password.exists():raise ValueError('Signing password missing')
 run(SDK['java'],'-jar',SDK['apksigner_jar'],'sign','--ks',key,'--ks-pass','file:'+str(password),'--out',out,aligned,log='sign.log')
 verify=run(SDK['java'],'-jar',SDK['apksigner_jar'],'verify','--verbose','--print-certs',out,log='signature-verification.txt')
 if 'Verified using v2 scheme (APK Signature Scheme v2): true' not in verify:raise ValueError('APK v2 verification failed')
 run(SDK['zipalign'],'-c','-P','16','4',out,log='alignment-verification.txt')
 unchanged=[]
 with zipfile.ZipFile(BASE) as original,zipfile.ZipFile(out) as result:
  if len(set(result.namelist()))!=len(result.namelist()):raise ValueError('Duplicate APK entries')
  if result.testzip():raise ValueError('APK CRC failed')
  for e in original.infolist():
   if e.filename in edits or e.filename not in result.namelist():continue
   before=hashlib.sha256(original.read(e.filename)).hexdigest();after=hashlib.sha256(result.read(e.filename)).hexdigest()
   if before!=after:raise ValueError('Preserved backend component changed: '+e.filename)
   unchanged.append({'path':e.filename,'sha256':after})
 cert=re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)',verify).group(1)
 report={'version':VERSION,'versionCode':VERSION_CODE,'package':'com.russiarp.moshud','apk':str(out),'bytes':out.stat().st_size,'sha256':sha(out),'baseSHA256':BASE_SHA,'signerSHA256':cert,'signatureVerified':True,'zipAlignment16KiB':True,'preservedEntries':unchanged,'addedEntries':added,'modifiedEntries':list(edits),'runtimeTested':False,'privateKeyPublished':False}
 (BUILD/'build-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in report.items() if k not in ['preservedEntries','addedEntries']}),flush=True)
if __name__=='__main__':main()
