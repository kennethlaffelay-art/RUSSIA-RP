"""Read-only bounded source/import prerequisites, not broad historic input closure."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1];GRAPH='work/engine-graphics-20261209/'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 direct={}
 for p in (G/'validation/qualification').glob('*qualification.json'):
  j=json.loads(p.read_bytes());direct.update(j.get('sourceBinding',{}));direct.update({v['path']:v['sha256']for v in j.get('artifactBinding',{}).values()if isinstance(v,dict)and'path'in v and'sha256'in v})
 assert len(direct)==341
 groups={
 'currentQualifiedPhase2CPUReplay':[GRAPH+'research/selector-fastpath/run_phase2.py',GRAPH+'research/selector-fastpath/phase2-preparation.json',GRAPH+'validation/android-smoke/lab_common.py',GRAPH+'toolchain/ndk.json'],
 'current245LABOriginalSourceHashGuards':[GRAPH+'validation/android-smoke/'+n for n in('ShadowBridge.java','SmokeInstrumentation.java','lab_common.py','build_labs.py','run_labs.py','test_guards.py','execute_wrapper_v2.py','execute_wrapper.py')],
 'packagingDerivationAndPythonImportClosure':[GRAPH+'build_apk.py',*[GRAPH+'release-tools/'+n for n in('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')],'work/scene-upgrade-20261206/build_game.py','work/unified-launch-20261206/client/backend/axml.py','work/unified-launch-20261206/client/backend/dex.py'],
 'canonicalABISealOriginal244FreezeAssertion':[GRAPH+'qa.json',*[GRAPH+'validation/qualification/'+n for n in('apk244-static-independent-qualification.json','graphics-integration-independent-qualification.json','material-activation-independent-qualification.json','scene244-abi-independent-qualification.json')]]}
 rows={}
 for purpose,names in groups.items():
  for name in names:
   p=W/name;assert p.is_file()and not p.is_symlink()and p.stat().st_size<=4*1024**2
   raw=p.read_bytes();row=rows.setdefault(name,{'path':name,'sha256':sha(raw),'bytes':len(raw),'alreadyInDirect341':name in direct,'purposes':[]});row['purposes'].append(purpose)
 assert len(rows)==24,(len(rows),list(rows))
 print(json.dumps({'alreadyDirect':[r['path']for r in rows.values()if r['alreadyInDirect341']]}))
 phase2=json.loads((W/GRAPH/'research/selector-fastpath/phase2-preparation.json').read_bytes());build=json.loads((W/GRAPH/'research/selector-fastpath/build-phase2-report.json').read_bytes())
 assert len(phase2['sourceBinding'])==9 and len(build['sourceBinding'])==45
 assert all(name in direct and direct[name]==pin for name,pin in {**phase2['sourceBinding'],**build['sourceBinding']}.items())
 currentwrapper=json.loads((G/'validation/wrapper-next/fixture-v2-build-report.json').read_bytes());assert len(currentwrapper['sourceBinding'])==37 and all(name in direct and direct[name]==pin for name,pin in currentwrapper['sourceBinding'].items())
 report={'schema':'rrp245-readonly-replay-prerequisite-addendum','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'24_small_concrete_prerequisites_for_prepared_current245_replay','directCanonicalFiveUnionCount':341,'proposedAdditionalFiles':list(rows.values()),'additionalFileCount':len(rows),'additionalBytes':sum(r['bytes']for r in rows.values()),'preparedPhase2SourcePinsAlreadyCovered':45,'preparedPhase2PrepPinsAlreadyCovered':9,'current245Wrapper37SourcePinsAlreadyCovered':True,'currentSelectorShaderInputs':'Graph/research/selector-fastpath/inputs.h embeds all216 native vertex+fragment byte strings. Current run_phase2.py checks phase2-preparation9 and build-phase2-report45; it does not require the445 historic capture files.','CPPRuntimeIncludeScope':'No concrete missing quoted project header after considering recorded -I directories and copied baseline/phase2 shared header. Drop-in CPPs are transfer files, not standalone TUs before insertion into their runtime directories.','externalEnvironment':['Exact official NDK r27d and Android/JDK/build-tools/ADB runtime from pinned descriptors; keys remain private and are never dependencies copied here.','Current Android execution additionally needs an authorized separate owned LAB process on the specified emulator/device; an archive is not the environment itself.','Inherited old GPU reruns require NumPy/Pillow and Windows SDK ANGLE/driver; native capture helpers additionally use Unicorn/Capstone and the old2.4.3APK path.'],'historicScopeLimits':['This lean addendum does not attempt every historic JSON profile-path descriptor or all original GLSL capture files.','Inherited Matte/Prelit/Car/Secondary pixel oracles load stage files referenced from their manifests. DirectGraph188 does not by itself close those full GPU reruns; preserve an explicit authenticated244source-snapshot reference for that purpose.','Current245 selector/wrapper byte-transfer checking uses prepared headers/source and saved evidence, not re-execution of all oldGPU suites.','Original phase1 CPU runner also checks445 old capture/source pins; phase1 is historical and not the current qualified Phase2 replay entry. Do not promise phase1 regeneration from this lean bundle.'],'noExtractionCopiesKeysBuildsOrGPU':True,'canonicalReportsOrOwnerFilesModified':False,'sourceSHA256':sha(Path(__file__).read_bytes())}
 p=OUT/'replay-prerequisite-addendum.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'additionalFiles':len(rows),'additionalBytes':report['additionalBytes'],'reportSHA256':sha(p.read_bytes()),'currentWrapper37AndPhase2SourcesAlreadyCovered':True}))
if __name__=='__main__':main()
