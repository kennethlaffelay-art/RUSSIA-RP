"""Read exact Java EGL policy/native callsites. No Android or native loading.
Uses pinned Google baksmali only to disassemble one class from the APK.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,struct,subprocess,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
sys.path.insert(0,str(W/'work/unified-launch-20261206/client/backend'))
from dex import Dex
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 apk=W/'outputs/RUSSIA-RP-2.4.3.apk';tools=W/'work/resource-import-20261207/shop-restore/toolchain'
 lock=tools/'toolchain-lock.json';jars=json.loads(lock.read_text('utf8'));jarpins=[]
 for row in jars:
  p=tools/Path(row['path']).name;assert p.stat().st_size==row['bytes']and sha(p.read_bytes())==row['sha256'];jarpins.append(pin(p))
 assert len(jarpins)==12
 tool=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
 output=R/'toolchain/smali';out=subprocess.run([tool['java'],'-Xmx192m','-cp',str(tools/'*'),'com.android.tools.smali.baksmali.Main','disassemble','-j','1','--debug-info','false','--code-offsets','--classes','Lcom/nvidia/devtech/NvEventQueueActivity;','-o',str(output),str(apk)+'/classes3.dex'],capture_output=True,timeout=30)
 assert out.returncode==0,out.stderr[:200]
 smalipath=output/'com/nvidia/devtech/NvEventQueueActivity.smali';smali=smalipath.read_text('utf8')
 selected={'InitEGLAndGLES2','initEGL','GetGLExtensions','makeCurrent','unMakeCurrent','cleanupEGL','createEGLSurface','destroyEGLSurface','swapBuffers'}
 methods={}
 for text in re.findall(r'(?ms)^\.method .*?^\.end method',smali):
  sig=text.splitlines()[0].split()[-1];name=sig.split('(')[0]
  if name in selected:methods[sig]=text
 assert len(methods)==len(selected)
 body='\n\n'.join(methods.values())+'\n';(R/'selected-EGL-methods.txt').write_text(body,encoding='utf8')
 helper=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_context_boundary',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 declared=[];dexes={};native={};java={}
 with zipfile.ZipFile(apk)as z:
  for dn in [n for n in z.namelist()if n.startswith('classes')and n.endswith('.dex')]:
   raw=z.read(dn);assert len(raw)<32*1024**2;dexes[dn]=sha(raw);d=Dex(raw)
   for c in d.classes:
    for met in c['methods']:
     if met['name']in('InitEGLAndGLES2','initEGL'):declared.append({'dex':dn,'class':c['name'],'method':met['name'],'prototype':met['prototype']})
     if c['name']=='Lcom/nvidia/devtech/NvEventQueueActivity;'and met['name']in selected:
      words=d.code(met);java[met['name']+met['prototype']]={'dex':dn,'wordCount':len(words),'codeWordsSHA256':sha(struct.pack('<'+'H'*len(words),*words)),'references':d.references(met)}
  for abi,expected in [('arm64-v8a','89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'),('armeabi-v7a','f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17')]:
   data=z.read('lib/'+abi+'/libGame.so');assert sha(data)==expected
   e,n=m.inventory(data,['_Z14NVEventEGLInitv','_Z21NVEventEGLMakeCurrentv','_Z23NVEventEGLUnmakeCurrentv','_Z21NVEventEGLSwapBuffersv'])
   native[abi]=n
 assert len(declared)==2 and all(r['class']=='Lcom/nvidia/devtech/NvEventQueueActivity;'for r in declared)
 report={'schema':'rrp-current-EGL-bootstrap-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'partial-static-contract-methodID-and-hooks-open','APK':'outputs/RUSSIA-RP-2.4.3.apk','DEXHashes':dexes,'declaredInitMethodsAcrossAll15DEX':declared,'javaMethods':java,'selectedSmali':pin(R/'selected-EGL-methods.txt'),'fullClassDisassemblySHA256':sha(smalipath.read_bytes()),'native':native,'disassemblerToolLock':pin(lock),'verifiedJars':jarpins,'nativeHelper':pin(helper),'scope':{'DEXAndELFReadOnly':True,'executedBaksmaliToolNotAPKClasses':True,'actualJNIExecuted':False,'actualEGLContextCreated':False,'driverCurrentGLVersionKnown':False,'nativeMethodIDBindingProven':False,'allNativeHooksAndCallersExcluded':False,'nativeARM32LinearDisassemblyMayIncludeLiteralPool':True,'noRuntimeOrProductionChanges':True},'observations':[{'id':'java-policy','finding':'InitEGLAndGLES2 attempts initEGL(3,24) only if input>=3 and no existing context; otherwise/failure resets configAttrs then tries initEGL(2,16), with one further retry. Return success alone is not GL version measurement.'},{'id':'context-attribs','finding':'initEGL builds contextAttrs [0x3098,inputVersion,0x3038], renderable type0x40 for version3 and0x4 otherwise. EGL_NO_CONTEXT passed as share context.'},{'id':'native-base-request','finding':'Game NVEventEGLInit ARM64 sets w3=2 before CallBooleanMethod; methodID binding/caller/hook closure remains a separate next step. Do not equate this to measured currentGL.'},{'id':'java-extensions','finding':'GetGLExtensions reads vendor, extensions, renderer and GL_VERSION, guarded by HasGLExtensions/gl/cachedSurfaceHolder. NativeRQinit has a different capability producer.'},{'id':'init-overrides','finding':'Only these two method declarations exist across all15DEX; reflection/dynamic/native interception not excluded.'}]}
 (R/'context-contract-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'javaMethods':len(java),'declaredInitMethods':len(declared),'DEXHashes':len(dexes),'nativeABIs':len(native),'selectedSmaliBytes':len(body.encode()),'currentDriverGLVersionMeasured':False,'methodIDBindingClosed':False}))
if __name__=='__main__':main()
