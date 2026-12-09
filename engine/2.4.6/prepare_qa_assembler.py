"""Derive a source-bound246 aggregator, preserving every binding/race guard."""
from pathlib import Path
import ast,hashlib,json
R=Path(__file__).resolve().parent;P=R.parent/'engine-perf-20261209/assemble_qa.py'
REQUIRED={'apk246-static-independent-qualification.json','graphics246-integration-independent-qualification.json','scene246-abi-independent-qualification.json','skin-normal-independent-qualification.json','skin-normal-android-independent-qualification.json'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();assert sha(raw)=='cc8335d895452610dc73854e8c6ae9914cc336fb5630280e35a2c756094b84bc';s=raw.decode();changes=[]
 def replace(a,b,count=1):
  nonlocal s
  assert s.count(a)==count,(a,s.count(a),count);s=s.replace(a,b);changes.append({'old':a,'new':b,'count':count})
 replace('reviewed245','reviewed246');replace('rrp-render245','rrp-render246');replace('2.4.5','2.4.6',s.count('2.4.5'));replace('build/game/245-','build/game/246-');replace('assets/render-upgrade-245/','assets/render-upgrade-246/');replace("'versionCode':99","'versionCode':100");replace("d['versionCode']==99","d['versionCode']==100")
 replace("BASE='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'","BASE='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'")
 old=next(line for line in s.splitlines()if line.startswith('REQUIRED='));replace(old,'REQUIRED={'+','.join(repr(x)for x in sorted(REQUIRED))+'}')
 replace("baseline=W/'outputs/RUSSIA-RP-2.4.4.apk'","baseline=W/'outputs/RUSSIA-RP-2.4.5.apk'")
 old="(s['status']=='passed'or(leaf=='scene245-abi-independent-qualification.json'and s['status']=='passed-scoped-Android-noContext-and-publicES2-LAB'))"
 new="(s['status']=='passed'or(leaf=='scene246-abi-independent-qualification.json'and s['status']=='passed-scoped-Android-noContext-and-publicES2-LAB')or(leaf=='skin-normal-independent-qualification.json'and s['status']=='passed-scoped-host-GPU-and-exact-source'))";replace(old,new)
 replace("'compatNativeBaselineVersion':'2.4.4'","'compatNativeBaselineVersion':'2.4.5'")
 replace("'qualificationType':'SELECTOR_EQUIVALENCE_ANDROID_LAB_AND_SIGNED_STATIC'","'qualificationType':'SKIN_NORMAL_EXACT_SOURCE_HOST_GPU_ANDROID_GLES2_ABI_SIGNED_STATIC'")
 replace("'selectorCPUOptimizationFullOnly':True","'selectorCPUOptimizationBothProfiles':True,'skinCombinedNormalCorrectionFullOnly':True")
 start=s.index("  'qualificationScope':");end=s.index("\n for p,(state,_)in CACHE.items()",start)
 new_scope="""  'qualificationScope':'Combined object and locally-constant blended-bone inverse transpose, conservative singular fallback, exact static program preservation and76secondary fingerprints. Independent host math/GPU/feedback plus actual Android GLES2 exact28skin programs, three-ABI JNI and signed APK payload verification; each of five seals retains its own scope.',
  'limits':['The full246 client was not installed or launched; no physicalARM phone, Game frame, production connection, actual model frequency or FPS result is claimed.', 'The correction is for locally constant skin weights. It does not account for spatial weight derivatives, remesh assets or rewrite bone animations.', 'Vertex arithmetic increases. Host DXBC instruction estimates are not mobile GPU timings or FPS.', 'Both profiles inherit the four244graphics components and245CPUselector optimization; only full includes the combined skin-normal correction. Compat retains exact FULL245native bytes.', 'Android uses isolated LAB packages and standalone software GLES2. TranslatedARM loading is not physicalARM graphics; ES3 is not qualified.', 'No new world/sky/headlight source, queue hook, shadow map, texture/model/cache replacement or native data transport is enabled by246.']}
""".rstrip()
 changes.append({'replacedScopeBlockSHA256':sha(s[start:end].encode()),'newScopeBlockSHA256':sha(new_scope.encode())});s=s[:start]+new_scope+s[end:]
 anchor=" inputs['combinedNativeBuild']=binding(scene)";replace(anchor,anchor+"\n cloud=R/'cloud-native/native246-windows-success.json';cp=json.loads(cloud.read_text('utf8'));assert cp['status']=='passed'and cp['sourceInputCount']==56 and cp['sourceSHA256']==sd['sourceSHA256'];assert all(cp['ABIs'][abi]['byteIdentical']and cp['ABIs'][abi]['actualSHA256']==sd['artifacts'][abi]['sha256']for abi in sd['artifacts']);inputs['independentCloudNativeRebuild']=binding(cloud)")
 # Extended Windows paths only change filesystem access, not recorded aliases.
 replace('import argparse,hashlib,json,re','import argparse,hashlib,json,re,os')
 anchor="R=Path(__file__).resolve().parent;W=R.parents[1].resolve();CACHE={}"
 replace(anchor,"def fs(p):\n text=str(p.absolute())\n return Path('\\\\\\\\?\\\\'+text)if os.name=='nt'and not text.startswith('\\\\\\\\?\\\\')else p\nR=fs(Path(__file__).resolve().parent);W=R.parents[1].resolve();CACHE={}")
 replace("p=p.resolve();assert p.is_relative_to(W)","p=fs(p.resolve());assert p.is_relative_to(W)")
 replace("Path(__file__).resolve().relative_to(W)","fs(Path(__file__).resolve()).relative_to(W)")
 ast.parse(s);out=R/'assemble_qa.py'
 if out.exists():assert out.read_bytes()==s.encode(),'Existing assembler differs from exact derivation'
 else:out.write_bytes(s.encode())
 (R/'provenance/qa-assembler-derivation.json').write_text(json.dumps({'schema':'rrp246-qa-assembler-derivation-v1','parentSHA256':sha(raw),'candidateSHA256':sha(out.read_bytes()),'changes':changes,'exactRequiredSeals':sorted(REQUIRED)},indent=2)+'\n');print(json.dumps({'assemblerSHA256':sha(out.read_bytes()),'requiredSeals':len(REQUIRED)}))
if __name__=='__main__':main()
