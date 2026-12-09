"""Seal read-only cache study provenance and fact/unknown matrix."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;WS=OUT.parents[3]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def binding(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def source(name,url,revision,support,limit='General/reference material; not actual runtime qualification.'):
 return {'name':name,'url':url,'accessedDateUTC':'2026-12-09','revision':revision,'use':support,'scopeLimit':limit}
def main():
 sources=[
  source('Android texture guidance','https://developer.android.com/games/optimize/textures','Current page browsed2026-12-09','Texture atlases, mipmapping and texture compression are distinct decisions. ASTC/ETC2 advice is general; engine support must be checked.'),
  source('Android SAF','https://developer.android.com/training/data-storage/shared/documents-files','Current page browsed2026-12-09','System picker grants access to provider URIs; project native filesystem access requires its own compatible storage path.'),
  source('Khronos S3TC','https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt','1.6,2013-07-15','RGB and RGBA DXT1 have different alpha semantics; DXT3/DXT5 are additional specific formats.'),
  source('Khronos anisotropy','https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_filter_anisotropic.txt','Last update2018-05-23','Anisotropy is texture-object state independent of min/mag modes; quality/performance remain implementation-dependent.'),
  source('librw native texture dispatch','https://github.com/aap/librw/blob/18532c2e13efbc1aa43f0b00b4459831f9414de0/src/texture.cpp#L466','Git18532c2e13efbc1aa43f0b00b4459831f9414de0','streamReadNative dispatches by platform ID. Read source slice466–490 via connected GitHub tool.'),
  source('librw GL raster reader','https://github.com/aap/librw/blob/18532c2e13efbc1aa43f0b00b4459831f9414de0/src/gl/gl3raster.cpp#L892','Git18532c2e13efbc1aa43f0b00b4459831f9414de0','GL native reader checks platform/subplatform/capabilities and reads per-level byte counts. Read source slice885–958.'),
  source('MobileTexDBEditor header reference','https://github.com/rod1onov98/MobileTexDBEditor/blob/329297b5c58e52a8388db635596694cfbdc108cb/src/TextureDb.cpp','Git329297b5c58e52a8388db635596694cfbdc108cb;blobebbd9a9b7b29a99aea147d5b918fe0f2a1e37772','Specific codec constants and independent header/RLE reference; actual pinned Game instructions remain authoritative for native mip tails.'),
  source('Current resource pack public identity','https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.0','Release473164669 queried2026-12-09','ReleaseAPI showed non-draft resources-bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854.zip,size33933648,digestSHA256bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854.','Public metadata observed; no fresh network download of the pack or future-availability promise.')]
 (OUT/'upstream-sources.json').write_text(json.dumps({'schema':'rrp-cache-study-external-sources-v1','sources':sources,'unavailableNotUsed':['https://gtamods.com/wiki/IMG_archive','https://gtamods.com/wiki/Item_Definition','https://gtamods.com/wiki/Collision_File','https://gtamods.com/wiki/Texture_Dictionary']},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 evidence=json.loads((OUT/'evidence.json').read_text('utf8'));drift=json.loads((OUT/'semantic-drift.json').read_text('utf8'));formats=json.loads((OUT/'native-format-samples.json').read_text('utf8'))
 rows=[
  ('identity','observed-current-artifact','APK2.4.3 SHA b5c6...,gen23,targetPIN9a88...,sourcePlan4f70...,313files3754691254B.', ['evidence.json'], 'Phone cache equivalence remains unproved.'),
  ('resource-pack','executed-read-only-integrity','Exact local33.9MBpackSHA matches currentplan and publicassetdigest;13HDR2recipes/106tiles allhashes/ranges/outputlengths checked.', ['evidence.json','inspect_contract.py'],'Not full3.75GBcache reconstruction/readback.'),
  ('model-server-drift','executed-targeted-static-comparison','390old/new source pins verified; five targeted tables unchanged;73vehiclelabels match and21skin contracts have no newly identified conflict.', ['semantic-drift.json','semantic_drift.py'],'No fullpreprocessor/SQLpolicy/running-memory/native appearance proof.'),
  ('native-format-suffix','executed-header-inventory','ETC-named g23 bank contains2457BC1+7BC3+3RGB565 explicitrecords and139aliases; recordoffsets/pins recorded.', ['native-format-samples.json','locate_native_samples.py'],'Suffix does not establish codec. Nativefallback and actualGPU support are separate.'),
  ('native-format-fallback','open-integration-research','Determine real GetRQFormat→RQ dispatcher→GL/direct or decode/alternate path under capability combinations.', ['native-format-samples.json'],'No defect inferred merely from BC1 in ETC-named bank; root researches actual native dispatcher.'),
  ('mip-tail','historical-native-instruction-proof','Pinned GameARM32/64 minimumBCblock pointer reuse requires special repeated constantBC1tail.', ['RULES.ru.txt'],'Prior report uses controlled allocation/virtual API stubs; no Game/driver proof.'),
  ('alpha','preserved-unactivated-scope','G23 changes243opaque textures/317variantrecords;47alpha+2headlight textures not activated.', ['evidence.json'],'No arbitraryalpha-cutout thresholds or newmaterialroles inferred.'),
  ('model-index','executed-declarative-profile-audit','All 45 IDE and 22 IPL payloads match actual APK target hashes: 10267610 bytes. Old 43 IDE registry omits BRWinter and trees_map. Explicit DATA/SAMP declarations contain 17278/17491 unique IDs and 15/14 IDs with different names.', ['registry-profiles.json','inspect_registry_profiles.py'],'Native bootstrap, implicit core preloads, path case handling and duplicate precedence remain separate proofs.'),
  ('model-core-preload','open-native-load-order-question','All 94 selected vehicle/skin names exist in standalone core IDE definitions, but none is declared explicitly by either GTA.DAT profile.', ['registry-profiles.json'],'Do not add duplicate core declarations blindly: actual native implicit preload path is unproved here.'),
  ('IPL-ID-LOD','executed-bounded-text-audit','No active IPL model ID is absent from explicit IDEs; local text LOD indices are within file arrays. DATA/SAMP have 38/43 IPL name versus IDE name disagreements.', ['registry-profiles.json'],'Name disagreements are audit witnesses, not asserted defects; native ID/name authority and combined streaming arrays require proof.'),
  ('world-interior','historical-exact-native-and-server-findings','Pinned CPhysical Add bounds and stream create/destroy churn explain distinct prior failures.', ['RULES.ru.txt'],'No current physicalphone reproduction; conservative bounds are not universalPCworld-limits.'),
  ('new-file-count','observed-client-code-gate','CacheGate.targets() requires313 entries; g23 resourcebuilder pins13rows/6changes.', ['RULES.ru.txt'],'New files/generations require coordinateddecoder/migration/test updates.'),
  ('namespace','observed-importer-code-policy','TXT/DAT hash16/DFFmaterial/TMB/affiliate dependencies must change together; special plate/remap/light names preserved.', ['RULES.ru.txt'],'No generalrenameornewID support assumed.'),
  ('storage-activation','observed-coordinator-contract','Read-onlyWake import, fixedRMLTbackend, stagedfullhashvalidation and versionedprepared/committed recovery.', ['RULES.ru.txt'],'SAFURI alone does not grant nativefopen; actual phone not inspected.'),
  ('physical-game','unverified','No phoneGame/streaming/physics/renderedframes were executed by this study.', ['evidence.json','semantic-drift.json'],'Do not promote static/host/VM evidence to physical validation.')]
 matrix=[{'id':i,'status':s,'finding':f,'evidence':e,'limits':l}for i,s,f,e,l in rows]
 priorities=[
  {'priority':'P0-learning','task':'Close native compressed-format dispatch/fallback per actual g23formats and bothABI/capability combinations; retain actualdriver gap.'},
  {'priority':'P1-learning','task':'Map nativebootstrap/redirect and effectiveIDE/IMG/TEXDB load order includingcase normalization before any client/cacheport.'},
  {'priority':'P1-repeatable-gate','task':'Re-run semanticmodel/role/paid/clothing/vehiclemapping drift check whenever the mod or catalog changes.'},
  {'priority':'P1-migration','task':'Design versioned target-count policy and legacy-journal migration before addinga314th publiccachepath.'},
  {'priority':'P2-validation','task':'Materialize nextgeneration into a fresh isolated workspace, runbounded recoverytests and validate on supported physicalAndroidGPU/profile without touching sourceWake.'}]
 anchors={
  'work/engine-upgrade-20261208/assets/client-patch/src/main/java/com/russiarp/unified/CacheGate.java':['a.length()==313','private static final String PIN','legacy-resource-target-manifest.json','j.put("phase","committed")','atomicText(ready'],
  'work/engine-upgrade-20261208/assets/prepare_overlay_plan.py':['Unexpected nested resource baseline','len(proof) != 13',"'cacheGeneration': 23",'Generation23'],
  'work/engine-upgrade-20261208/assets/texture_mips.py':['FORMATS =','def parse_record','shared_min_block','PROTECTED ='],
  'work/resource-import-20261207/models-audit/inspect_texdb.py':['def hash16','def load','Dangling/cyclic alias'],
  'work/resource-import-20261207/models-audit/inspect_dff.py':['def chunks','def inspect','RwMatrix is four'],
  'work/resource-import-20261207/models-audit/build_overlay.py':['usedhash','namespace[n]','model_signature(check)'],
  'work/engine-evening-20261208/lighting/skinned-multi/captured/flags-000060c2-bones32-quality3.vertex.glsl':['uniform highp vec4 Bones[96]','BlendIndexArray.x*3']}
 lines=[]
 for name,needles in anchors.items():
  p=WS/name;text=p.read_text('utf8');ls=text.splitlines()
  lines.append({**binding(p),'anchors':{n:[i+1 for i,l in enumerate(ls)if n in l]for n in needles}})
 result={'schema':'rrp-cache-study-fact-matrix-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'study-complete-read-only','factsAndLimits':matrix,'priorities':priorities,'localCodeAnchors':lines,
  'artifacts':[binding(OUT/n)for n in('RULES.ru.txt','evidence.json','native-format-samples.json','semantic-drift.json','registry-profiles.json','upstream-sources.json','inspect_contract.py','locate_native_samples.py','semantic_drift.py','inspect_registry_profiles.py','migration-receipt.json')],
  'cacheModified':False,'serverModified':False,'APKModified':False,'GameExecuted':False,'physicalPhoneInspected':False,'largeCacheReconstructed':False,'secretsCopied':False,'sealScriptSHA256':sha(__file__)}
 p=OUT/'matrix.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'facts':len(matrix),'priorities':len(priorities),'artifacts':len(result['artifacts']),'matrixSHA256':sha(p),'rulesSHA256':sha(OUT/'RULES.ru.txt')}))
if __name__=='__main__':main()
