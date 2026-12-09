"""Read-only baseline coverage audit and source-bound new candidate inventory."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[3];L=W/'work/engine-late-20261208'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):return {'path':path.relative_to(W).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def main():
 manifest_path=OUT/'matte-profile-manifest.json';manifest=json.loads(manifest_path.read_text('utf8'))
 assert sha(manifest_path)=='703df65a1a2626c0b3be46ba13279207d898bbeb93cfdb41f69752035038cfb8'
 assert manifest['profileCount']==96 and manifest['uniqueFinalPairCount']==60
 for row in manifest['profiles']:
  for field in ('stages','rawStages'):
   for value in row[field].values():assert bind(W/value['path'])==value
  assert not row['BonesParameterPresent']and not row['vertexColorSemanticFlag']
 files=[L/'materials/material_link.cpp',L/'materials/material_transform.cpp',L/'lighting/lighting_transform.cpp',
  L/'lighting/skin_transform.cpp',L/'lighting/multi-directional-next/multi_transform.cpp',
  L/'lighting/skinned-multi/skinned_multi_transform.cpp',L/'lighting/gradient-next/gradient_transform.cpp',
  L/'normal_math/normal_adapter.cpp',L/'shadows/shadow_filter.cpp',L/'shadows/shadow_v2.cpp',
  OUT/'capture_matte_profiles.py',Path(__file__).resolve()]
 source={p.relative_to(W).as_posix():sha(p)for p in files}
 original=W/'work/engine-upgrade-20261208/lighting'
 artifacts={'matteNativeProfiles':bind(manifest_path),'resourceSnapshot':bind(OUT/'resource-snapshot.json'),
  'published243QA':bind(L/'qa.json'),'priorLightingCoverageNotes':bind(original/'README.txt'),
  'priorSkyBoundaryResearch':bind(original/'sky-research/README.txt')}
 report={'schema':'rrp-morning-graphics-compatibility-readonly-audit-v1','status':'completed-scoped-audit',
  'createdUTC':datetime.now(timezone.utc).isoformat(),'baselineVersion':'2.4.3','baselineCode':97,
  'scope':'Read-only baseline shader coverage, known world/sky/transparency/shadow boundaries and resource inventory. New exact native captures are written only under this audit directory; no runtime edit or GPU qualification yet.',
  'sourceBinding':source,'artifactBinding':artifacts,
  'selectedCandidate':{'name':'Per-fragment matte directional lighting with existing uniforms',
   'exactPositiveGaps':['0x2002 untextured matte primary directional','0x2022 textured matte primary directional'],
   'extendedInventory':'1/2/3 directional combinations2000/6000/e000 +normal/material base2, optional texture20/fog400/alpha4;24flags×4quality96captures,60unique final pairs.',
   'whyCurrentlyUncovered':'All strict lighting/skin/multi known pairs contain environment/specular or skin families; the generic old transform requires the exact vE/EnvMap block. Matte captures contain neither EnvMap/vE/Out_Spec nor Bones. The gradient exact0x10 pair also differs. No candidate becomes ready, so inverse-transpose normal adapter is skipped for this family.',
   'visualOpportunity':'Smooth/interpolated curved normals can gain correct per-pixel Lambert response; nonuniform/sheared/mirrored ObjMatrix normals can gain existing inverse-transpose correction. Constant-normal flat roads can remain visually identical; no broad-world frequency measurement is claimed.',
   'activationContract':['Strict full native pair allowlist, same ambient/emissive/MaterialDiffuse and primary/secondary/tertiary uniform transport.',
    'Preserve raw or primary-only rrWrap and post-sum rrShoulder/clamp per exact profile. Do not normalize light uniforms or wrap secondary lights.',
    'Preserve old lowp Out_Color alpha, texture/rrDiffuse sampling, Fogmix*.92 and final AlphaModulate multiplication exactly in order.',
    'Keep VertexColor10/Bones80/100/unknown profiles on fallback initially; require actual normal-adapter application, highp/budget gates and original link rollback.'],
   'qualificationNeeded':['Actual host EGL compile/link and independent pixel oracle on60pairs, known2/3Dir/alpha/fog controls and nonunit directions/RGB>1.',
    'Curved-normal before/after witness plus constant-normal and emissive/all-lights-off alpha controls.',
    'Nonuniform/mirror/shear/zero-normal finite cases, maxvarying fallback and uniform/attribute reflection preservation.',
    'Final integrated wrapper ownership/current/pending/rollback/source rejection checks; static ARM/APK gates remain separate.']},
  'otherBoundaries':['Generic untextured/transparent programs can be shared by sky, world effects and UI; existing exhaustive sky-role research does not license a global sky-only shader effect.',
   'Current shadow changes preserve inherited filter/caster behavior. More casters, cascades or positional shadowed lights require new depth/scene-role/lifetime evidence; no same-uniform matte change creates them.',
   'Unlit GlobalColor gradient improvement and anisotropy are already present in243; repeating those is not a new improvement.',
   'Normal maps require authored companion maps, tangent/handedness/material association and texture-unit/uniform transport; absent that data, a claimed normal-mapped renderer would be unsupported.',
   'Transparency is not globally convertible to premultiplied/linear blending without actual blend/role ownership. Matte candidate must preserve alpha math rather than infer a material category.'],
  'resourcePlan':{'preferred':'Existing Intel ANGLE small pbuffer +sequential64MiB CPU capture/compile jobs; no second AVD without parent plan.',
   'reason':'Disk has~7.3GiB free, but initial physical free memory was only~1.14GiB while the existing userAVD5580 owns4GiB. Additional parallel memory pressure risks paging despite disk availability.',
   'availableADB':'5037 running/no devices;5038 running/emulator5580 only. No physical Android device observed; no device shell/install/control by this audit.',
   'ES2QualificationLimit':'Host requested ES2 previously returned actual ES3. GLSL100 compile on that context is not actual ES2-driver proof.'},
  'actualGame':False,'actualGLDriverTestInThisAudit':False,'AVDStarted':False,'productionModified':False,
  'limits':['Controlled flags/source families do not prove actual model/material prevalence or a physical game frame.',
   'Existing broad generic transform may accept more structurally matching environment profiles than its historical fixture list; fixture counts are not an exhaustive runtime census.',
   'No FPS/temperature/visual improvement is claimed until candidate-specific real-driver and final integration qualification.']}
 assert all(sha(W/path)==pin for path,pin in source.items())
 target=OUT/'graphics-audit.json';assert not target.exists()
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'profiles':96,'uniqueFinalPairs':60}))
if __name__=='__main__':main()
