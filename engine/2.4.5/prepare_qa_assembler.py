"""Derive the245 evidence aggregator from the source-bound244 aggregator."""
from pathlib import Path
import ast,hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-graphics-20261209';W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 qraw=(OLD/'qa.json').read_bytes();assert sha(qraw)=='c4f21c6f43cb7637dc868de40124d4c91ca62045c54b62fadaa88c39de58a7b6'
 q=json.loads(qraw);p=OLD/'assemble_qa.py';raw=p.read_bytes();assert sha(raw)==q['sourceBinding'][p.relative_to(W).as_posix()]
 s=raw.decode();parent=sha(raw)
 def change(a,b,count=1):
  nonlocal s
  assert s.count(a)==count,(a,s.count(a));s=s.replace(a,b)
 change('b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae','3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d')
 change('RUSSIA-RP-2.4.3.apk','RUSSIA-RP-2.4.4.apk')
 change("'build/game/244-'","'build/game/245-'")
 change("d['versionCode']==98","d['versionCode']==99")
 change('render-upgrade-244/feature.json','render-upgrade-245/feature.json')
 change('rrp-render244-qa-v1','rrp-render245-qa-v1')
 change("'version':'2.4.4','versionCode':98","'version':'2.4.5','versionCode':99")
 change("'compatNativeBaselineVersion':'2.4.3'","'compatNativeBaselineVersion':'2.4.4'")
 change('explicitly reviewed 244','explicitly reviewed245')
 names=['selector-optimization-independent-qualification.json','shader-byte-equivalence-independent-qualification.json','graphics245-integration-independent-qualification.json','scene245-abi-independent-qualification.json','apk245-static-independent-qualification.json']
 node=next(n for n in ast.parse(s).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='REQUIRED'for t in n.targets))
 change(ast.get_source_segment(s,node),'REQUIRED={'+','.join(repr(n)for n in sorted(names))+'}')
 change("assert s['status']=='passed'and all", "assert (s['status']=='passed'or(leaf=='scene245-abi-independent-qualification.json'and s['status']=='passed-scoped-Android-noContext-and-publicES2-LAB'))and all")
 change("'newComponentsFullOnly':", "'inheritedGraphicsBothProfiles':")
 change("'qualificationType':'COMPONENT_ANDROID_LAB_AND_SIGNED_STATIC'", "'qualificationType':'SELECTOR_EQUIVALENCE_ANDROID_LAB_AND_SIGNED_STATIC'")
 tree=ast.parse(s);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
 result=next(n.value for n in main.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='result'for t in n.targets))
 entries={k.value:v for k,v in zip(result.keys,result.values)if isinstance(k,ast.Constant)}
 change(ast.get_source_segment(s,entries['qualificationScope']),repr('Exact selector validation/edit-body equivalence, all144 necessary predicates and216 raw/432 fallback outputs; recorded Android CPU12539checks; historical244pixel semantics explicitly transferred. New actual245Android softwareGLES2 wrapper6479checks and3ABI JNI1746checks plus official signed static APK preservation; each seal states its precise scope.'))
 limits=['The full245 client was not installed or launched; no physicalARM phone, production connection, Game frame, real material frequency or FPS result is claimed.',
  'The optimization changes selector CPU preparation, not graphics relative to244. Both profiles inherit the four244graphics components; only full contains the new CPU optimization.',
  'AndroidLAB uses separate packages/softwareSwiftShader GLES2; translatedARM loading is not physicalARM GPU execution. ES3 was not qualified.',
  'Historical four244pixel oracles retain their original scope/limits. Exact code/output equivalence transfers shader semantics; no new pixel oracle is silently claimed.',
  'Measured timings are Androidx64 laboratory selector CPU only. Cold bytes are cumulative allocation requests, not peak/resident memory or FPS/thermal measurements.',
  'No point/spotlight producer, world/HUD hook, shadow-map renderer, texture/vehicle/skin/cache rewrite is enabled by245. Existing directional transport and conservative fallback remain.']
 change(ast.get_source_segment(s,entries['limits']),repr(limits))
 change("'gameBridgeInstalled':False,'validations':validations", "'gameBridgeInstalled':False,'selectorCPUOptimizationFullOnly':True,'validations':validations")
 target=R/'assemble_qa.py';compile(s,str(target),'exec')
 if target.exists():assert target.read_bytes()==s.encode()
 else:target.write_bytes(s.encode())
 (R/'qa-assembler-derivation.json').write_text(json.dumps({'schema':'rrp245-qa-assembler-derivation-v1','parentSHA256':parent,'assemblerSHA256':sha(target.read_bytes()),'seals':sorted(names),'newNativeOrGameExecution':False},indent=2)+'\n')
 print(json.dumps({'assemblerSHA256':sha(target.read_bytes()),'requiredSeals':len(names)}))
if __name__=='__main__':main()
