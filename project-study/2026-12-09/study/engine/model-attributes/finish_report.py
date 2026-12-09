"""Write sanitized claims/check matrix and an immutable metadata manifest.
Only this study directory is written; asset files and other studies are untouched.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return json.loads((OUT/n).read_text('utf8'))
def save(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 a=read('aggregate.json');s=read('supplemental.json');t=read('tangent-inputs.json');p=read('cache-provenance.json');v=read('shader-compatibility.json')
 assert (a['models'],a['cars'],a['skins'])==(94,73,21)
 assert t['totals']['zeroNormalReferencedByNondegeneratePositionTriangles']==0
 facts=[
  ('selection','confirmed_static','94 selected models: 73 vehicles and 21 skins; not all donor models.',['attributes.json','model-table.json']),
  ('payload_integrity','confirmed_fresh_bounded','94 source DFF hashes and 127 overlay counterpart hashes match historical modelProof; non-texture leaf payload invariants pass.',['attributes.json']),
  ('cache_link','confirmed_pin_linkage','Current APK embedded target/source-plan pins match the three model IMG overlay outputs. Whole APK/IMG/pack hashes are inherited from named evidence.',['cache-provenance.json']),
  ('core_layout','confirmed_static','1090 non-native geometry chunks; all have one morph target with positions and normals.',['attributes.json','aggregate.json']),
  ('uv_sets','confirmed_static','840 geometry chunks have one UV set, 249 have two, one BMX geometry has none.',['supplemental.json']),
  ('vertex_color','confirmed_core_schema','No core PRELIT arrays or extra-night-color chunk 0x253f2f9 in selected data; opaque extensions remain unqualified.',['aggregate.json','supplemental.json']),
  ('material_alpha','confirmed_static_limited','417 core material alpha values are below 255; actual blend/alpha-test/pass classification is unknown.',['supplemental.json']),
  ('normal_review','confirmed_static','411 normal lengths differ from unit length by >0.01; 129 near-zero normals participate only in zero-area position triangles.',['tangent-inputs.json','supplemental.json']),
  ('skin_weights','confirmed_static','All 21 skins contain significant fourth weights, total 36956 vertices, max fourth≈0.22865. Four influences must be preserved.',['attributes.json','aggregate.json']),
  ('bone_indices','confirmed_static_limited','All selected skins have 32 bones; all raw index bytes, including zero-weight slots, are <=31. This is not a universal renderer palette limit.',['attributes.json','aggregate.json']),
  ('captured_xyz','confirmed_exact_historical_text','One controlled captured variant uses xyz only; no fourth matrix contribution or handwritten remainder appears. This does not identify current runtime selector.',['shader-compatibility.json']),
  ('current_xyzw','confirmed_source_receipt','Current known skin-profile inventory has 28 pairs: 10 xyz and 18 xyzw. Its header SHA matches its pinned build report. Actual selected model/pass matching remains unknown.',['shader-compatibility.json']),
  ('uv_degeneracy','confirmed_static_thresholded','86265 nondegenerate position triangles have UV0 determinant near zero; UV1 cannot be presumed an authored lightmap/normal-map set.',['tangent-inputs.json']),
  ('tangents','format_boundary','No tangent array in the checked core geometry schema; custom extension payloads were not fully interpreted. No tangent basis or PBR semantics inferred.',['local-source-evidence.json','GUIDE.ru.txt']),
  ('draw_budget','measurement_unknown','Geometry, atomic, material and logical vertex-byte counts are inventory values, not actual GPU draw calls, strides or memory residency.',['model-table.json','supplemental.json']),
  ('appearance','runtime_unknown','No current physical phone frame, animated pose, LOD/damage state, GPU upload layout, or FPS was verified.',['GUIDE.ru.txt']),
  ('ownership','reference_boundary','Vendored librw documents stream layout but does not establish that reVC singleplayer renderer is the active SAMP/CRMP rendering path.',['local-source-evidence.json']),
  ('activation','not_performed','No asset/model/native/server change, binary export, cache activation, Game, GLES, emulator, SQL or FTP action performed in this scope.',['GUIDE.ru.txt'])
 ]
 save('facts.json',{'schema':'rrp-selected94-fact-boundary-matrix-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'claims':[{'id':k,'status':st,'claim':c,'evidence':e}for k,st,c,e in facts]})
 save('SOURCES.json',{'schema':'rrp-selected94-primary-sources-v1','accessedDateUTC':'2026-12-09',
  'external':[
   {'url':'https://raw.githubusercontent.com/aap/librw/master/src/geometry.cpp','purpose':'Primary upstream stream layout reference. Local vendored file is independently pinned; master is not assumed byte-identical or active renderer.'},
   {'url':'https://raw.githubusercontent.com/aap/librw/master/src/skin.cpp','purpose':'Primary skin stream header, index/weight and inverse-matrix layout reference.'},
   {'url':'https://github.com/mmikk/MikkTSpace','purpose':'Author primary repository for consistent tangent-space generation across baking/runtime tooling.'},
   {'url':'https://raw.githubusercontent.com/mmikk/MikkTSpace/master/mikktspace.h','purpose':'Primary tangent-space interface and seam/handedness contract; no source imported or generator executed.'},
   {'url':'https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html','section':'3.7.2 mesh tangents and 3.9 materials','purpose':'Reference example of explicit tangent handedness and base-color versus material-data color spaces. Not a current CRMP asset format claim.'}],
  'localSourceEvidence':bind(OUT/'local-source-evidence.json'),
  'primaryProjectInputs':read('attributes.json')['inputs'],
  'currentKnownProfileInventory':v['currentKnownProfileInventory'],
  'readOnlyScope':'All external sources browsed. No upstream scripts, renderer binaries or asset builders executed.'})
 checks=[
  ('source-selection-pins','PASS','Implemented','inspect_selected.py','94 names, IDs, historical before hashes and structural selected metadata matched.'),
  ('overlay-target-payloads','PASS','Implemented','inspect_selected.py','127 selected counterpart hashes and protected leaf payload invariants matched.'),
  ('current-cache-output-pins','PASS_PIN_ONLY','Implemented','summarize_attributes.py','Three model IMG outputs match current APK target/source plan. No phone installation observation.'),
  ('finite-and-range-structure','PASS_STATIC','Reused pinned parser','inspect_selected.py','Frozen parser validates float finiteness/chunk bounds/material and weighted bone indices for selected data.'),
  ('required-normal-availability','PASS_STATIC','Implemented','inspect_selected.py','All selected morph targets contain normals; normal quality reviewed separately.'),
  ('normal-zero-references','REVIEW_CLOSED_FOR_ZERO_NORMALS','Implemented','inspect_tangent_inputs.py','129 zero normals occur only in zero-area triangles. No automatic normal repair or runtime image verdict.'),
  ('vertex-color-default','REQUIRES_RENDERER_CONTRACT','Proposed','No active binding witness','Selected core PRELIT absent. Qualify per-pass constant/default color or actual optional binding.'),
  ('required-uv-input','REQUIRES_PASS_SELECTOR','Proposed','No active selector witness','One nonempty BMX geometry lacks UV; do not universally require TexCoord0. UV1 semantics unknown.'),
  ('four-weight-support','AVAILABLE_VARIANTS_SELECTION_UNKNOWN','Partially established','shader-compatibility.json','Assets require four weights and current known-profile base contains xyzw variants. Model/pass selector remains unknown.'),
  ('tangent-uv-basis','REQUIRES_AUTHORED_CONTRACT','Proposed','No tangent generator executed','Normal maps require selected UV, handedness/seam policy and guard on UV degeneracies.'),
  ('material-alpha-pass','UNKNOWN','Proposed','No runtime draw/pass state witness','Core alpha and texture/plugin/native state must be combined before changing opaque/blended/shadow handling.'),
  ('pbr-map-semantics','UNKNOWN','Proposed','No authored material manifest','Do not infer metallic/roughness/normal or sRGB intent from texture aliases or polygon count.'),
  ('device-palette-and-upload','UNKNOWN','Deferred runtime','No Game/GPU action','Verify actual shader limits, VBO packing and selected palette on exact target build/device.'),
  ('animation-visual-performance','UNKNOWN','Deferred runtime','No Game/GPU action','Check poses, accessories, vehicle damage/LOD and frame CPU/GPU measurements after authorized candidate implementation.')]
 save('CONTRACT-CHECKS.json',{'schema':'rrp-selected94-static-contract-check-matrix-v1',
  'checks':[dict(zip(('id','verdict','implementation','toolOrEvidence','interpretation'),r))for r in checks],
  'recommendation':'Extend the existing bounded metadata auditors with explicitly evidenced per-pass selectors; unknown native/browser/model mapping must remain UNKNOWN. No speculative automatic activation.'})
 # Manifest excludes itself and locks only owned files. No product file is written.
 files=[bind(p)for p in sorted(OUT.iterdir())if p.is_file()and p.name!='MODEL-ATTRIBUTES-MANIFEST.json']
 save('MODEL-ATTRIBUTES-MANIFEST.json',{'schema':'rrp-selected94-render-attributes-study-seal-v1',
  'createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed_static_metadata_only',
  'files':files,'totalBytes':sum(r['bytes']for r in files),'scope':OUT.relative_to(WS).as_posix(),
  'productChanges':False,'GameOrGPUExecuted':False,'binaryAssetsExported':False,
  'actualSelectorQualified':False,'physicalPhoneFrameQualified':False})
 print(json.dumps({'files':len(files),'bytes':sum(r['bytes']for r in files),'claims':len(facts),
  'checks':len(checks),'manifestSHA256':sha((OUT/'MODEL-ATTRIBUTES-MANIFEST.json').read_bytes())}))
if __name__=='__main__':main()
