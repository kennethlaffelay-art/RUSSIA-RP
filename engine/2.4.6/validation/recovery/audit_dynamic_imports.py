"""Resolve eight concrete helper expressions without importing their modules."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;ROOT=R.parents[1];W=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 closure=json.loads((R/'closure-report.json').read_bytes());deps=json.loads((ROOT/'recovery-dependencies/manifest.json').read_bytes());required=json.loads((ROOT/'recovery-dependencies/required-stage-files.json').read_bytes());included={row['originWorkspacePath']:row for row in deps['files']};included.update({row['path']:row for row in required['files']})
 explicit={
 'work/engine-graphics-20261209/build_apk.py':('work/scene-upgrade-20261206/build_game.py',"helper=load('rrp240_scene_helpers',WS/'work/scene-upgrade-20261206/build_game.py')"),
 'work/engine-skin-20261210/build_apk.py':('work/scene-upgrade-20261206/build_game.py',"helper=load('rrp240_scene_helpers',WS/'work/scene-upgrade-20261206/build_game.py')"),
 'work/engine-graphics-20261209/validation/matte-independent/helpers/tracked_vm.py':('work/engine-graphics-20261209/validation/matte-independent/helpers/vm_elf.py',"Path(__file__).with_name('vm_elf.py')"),
 'work/engine-graphics-20261209/validation/prelit-independent/helpers/tracked_vm.py':('work/engine-graphics-20261209/validation/prelit-independent/helpers/vm_elf.py',"Path(__file__).with_name('vm_elf.py')"),
 'work/engine-night-20261210/source-audit/prove_v3_primary_equivalence.py':('work/engine-graphics-20261209/lighting/car-next/pure_vm.py',"helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py'"),
 'work/engine-night-20261210/sky-validation/skin-review/verify_source_closure.py':('work/engine-graphics-20261209/lighting/car-next/pure_vm.py',"helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py'"),
 'work/engine-night-20261210/source-audit/test_full_overlay_gpu.py':('work/engine-night-20261210/source-audit/test_skin_gpu_v2.py',"helper=R/'test_skin_gpu_v2.py'"),
 'work/engine-graphics-20261209/research/material-activation-audit/probe_activation.py':('work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py',"base=module('material_activation_loader',W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py')")}
 assert len(closure['dynamicImportExpressions'])==8;rows=[]
 for item in closure['dynamicImportExpressions']:
  target,anchor=explicit[item['path']];source=W/item['path'];text=source.read_text('utf8');assert anchor in text and target in included
  p=W/target;data=p.read_bytes();assert sha(data)==included[target]['sha256']and len(data)==included[target]['bytes'];rows.append({'source':item['path'],'sourceSHA256':sha(source.read_bytes()),'expressionLine':item['line'],'expression':item['text'],'concreteCallsiteAnchor':anchor,'resolvedHelper':target,'helperSHA256':sha(data),'helperBytes':len(data),'includedInAliasOrStageManifest':True})
 for target in('work/scene-upgrade-20261206/native-research/audit_shadows.py','work/unified-launch-20261206/client/backend/axml.py','work/unified-launch-20261206/client/backend/dex.py'):
  assert target in included;data=(W/target).read_bytes();assert sha(data)==included[target]['sha256']
 report={'schema':'rrp246-static-dynamic-import-prerequisite-audit-v1','status':'passed-eight-concrete-helper-targets-included','resolved':rows,'unresolvedConcreteCurrentReplayHelpers':0,'transitiveAuditShadowsAxmlDexIncluded':True,'moduleCodeImportedOrExecuted':False,'nativeCodeExecuted':False,'privateKeysRead':False,'sourceSHA256':sha(Path(__file__).read_bytes()),'dependencyManifestSHA256':sha((ROOT/'recovery-dependencies/manifest.json').read_bytes()),'requiredStageManifestSHA256':sha((ROOT/'recovery-dependencies/required-stage-files.json').read_bytes()),'scope':'Exact frozen scripts/callsites only. Generic helper functions do not qualify arbitrary new future path arguments or external package/toolchain installations.'}
 out=R/'dynamic-import-prerequisites.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'resolved':len(rows)}))
if __name__=='__main__':main()
