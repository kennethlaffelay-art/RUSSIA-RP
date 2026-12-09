"""Static EGL configuration/field-write inventory; no driver/Android execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
sys.path.insert(0,str(W/'work/unified-launch-20261206/client/backend'))
from dex import Dex
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 selected=R/'selected-EGL-methods.txt';rawclass=R/'toolchain/smali/com/nvidia/devtech/NvEventQueueActivity.smali'
 ref=json.loads((R/'context-contract-v1.json').read_text('utf8'));assert sha(rawclass.read_bytes())==ref['fullClassDisassemblySHA256']
 smali=rawclass.read_text('utf8');ctor=next(t for t in re.findall(r'(?ms)^\.method .*?^\.end method',smali)if t.startswith('.method public constructor <init>('))
 (R/'NvEvent-constructor.txt').write_text(ctor+'\n',encoding='utf8')
 fields={'configAttrs','contextAttrs','redSize','greenSize','blueSize','alphaSize','stencilSize','depthSize'};rows=[];otherOwners=[];dexes={};totalmethods=0
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for dn in [n for n in z.namelist()if n.startswith('classes')and n.endswith('.dex')]:
   raw=z.read(dn);dexes[dn]=sha(raw);assert dexes[dn]==ref['DEXHashes'][dn];d=Dex(raw)
   relevant={i:f for i,f in enumerate(d.fields)if f['name']in fields}
   if not relevant:continue
   for c in d.classes:
    for met in c['methods']:
     totalmethods+=1;words=d.code(met)
     for r in d.references(met):
      f=r.get('field',{});at=r['word_offset']
      if f.get('name')not in fields or words[at]&255 not in(0x59,0x5b):continue
      row={'dex':dn,'class':c['name'],'method':met['name'],'prototype':met['prototype'],'wordOffset':at,'opcode':hex(words[at]&255),'field':f,'nearbyCodeWords':words[max(0,at-8):at+5],'methodWordsSHA256':sha(struct.pack('<'+'H'*len(words),*words))}
      if f['class']=='Lcom/nvidia/devtech/NvEventQueueActivity;':rows.append(row)
      else:otherOwners.append({'class':c['name'],'field':f,'method':met['name']})
 defaults={'redSize':5,'greenSize':6,'blueSize':5,'alphaSize':0,'depthSize':16,'stencilSize':0,'configAttrs':None,'contextAttrs':None}
 # Illustrations apply the read scoring expression; they do not execute APK code.
 candidates=[]
 for name,rgba,depth,stencil in [('RGB565-D16',(5,6,5,0),16,0),('RGB565-D16-S8',(5,6,5,0),16,8),('RGB565-D24',(5,6,5,0),24,0),('RGB888-D16',(8,8,8,0),16,0),('RGBA8888-D24-S8',(8,8,8,8),24,8)]:
  score=(sum(abs(a-b)for a,b in zip(rgba,(5,6,5,0)))<<16)+(abs(depth-16)<<8)+abs(stencil)
  candidates.append({'name':name,'RGBA':rgba,'depth':depth,'stencil':stencil,'scoreForBaseRequest2Depth16':score})
 report={'schema':'rrp-EGL-config-selection-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceProofSHA256':sha((R/'context-contract-v1.json').read_bytes()),'selectedMethodsSHA256':sha(selected.read_bytes()),'constructorSHA256':sha((R/'NvEvent-constructor.txt').read_bytes()),'DEXHashes':dexes,'staticFieldWriteSites':rows,'otherSimilarlyNamedFieldOwners':otherOwners,'methodBodiesScanned':totalmethods,'defaultsFromConstructor':defaults,'configuration':{'renderableType':{'version3':'0x40','other':'0x4'},'appendedSizeAttributes':['EGL_RED_SIZE','EGL_GREEN_SIZE','EGL_BLUE_SIZE','EGL_ALPHA_SIZE','EGL_STENCIL_SIZE','EGL_DEPTH_SIZE=p2'],'EGLChooseConfigCapacity':20,'score':'(sum(abs(actualRGBA-requestRGBA)) <<16) + (abs(actualDepth-p2)<<8) + abs(actualStencil-requestStencil)','bestScoreInitial':16777216,'replaceOnlyIfStrictlySmaller':True,'extraInitialAttributesCheckedWithBitmask':True,'contextShare':'EGL_NO_CONTEXT'},'illustrativeCandidates':candidates,'scope':{'all15DEXIdentityChecked':True,'baseNvFieldWritesEnumerated':True,'reflectionNativeOrDynamicFieldWritesExcluded':False,'candidateScoreExamplesAreMathNotAPKExecution':True,'driverConfigListOrChosenConfigKnown':False,'actualFramebufferColorDepthStencilOrMSAARead':False,'newRuntimeCodeOrAssetsWritten':False},'sources':[{'url':'https://registry.khronos.org/EGL/specs/eglspec.1.5.pdf','readUTC':'2026-12-09','role':'table3.4 AtLeast color/depth/stencil matching; actual attributes and allocation distinct'}],'sourceSHA256':sha(Path(__file__).read_bytes())}
 (R/'config-selection-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'baseNvFieldWriteSites':len(rows),'otherNamedFieldSites':len(otherOwners),'methodsScanned':totalmethods,'selectedFramebufferMeasured':False,'constructorDefaults':defaults}))
if __name__=='__main__':main()
