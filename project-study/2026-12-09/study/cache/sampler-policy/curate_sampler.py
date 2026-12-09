"""Seal compact sampler findings and exact input/receipt bindings, append only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_seal_base',OUT/'inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def load(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
def pin(p):return dict(path=p.relative_to(b.WS).as_posix(),bytes=p.stat().st_size,sha256=b.sha(p.read_bytes()))
def main():
 pins=load('pinned-inputs.json');apk=b.WS/pins['APK']['path'];assert b.sha(apk.read_bytes())==pins['APK']['sha256']
 for row in pins['sourceFiles']+pins['inheritedReceipts']:assert b.sha((b.WS/row['path']).read_bytes())==row['sha256']
 proof=load('proof-v1.json');rw=load('rw-policy-proof-v1.json');trans=load('cache-transitions-v1.json');policy=load('policy-static-v2.json')
 vtables={abi:load('edges-'+abi+'.json')['virtualTablesAfterELFRelocations']for abi in b.PINS}
 b.save('virtual-table-bindings.json',dict(schema='rrp-sampler-virtual-table-bindings-v1',ABIs=vtables,scope='Guest ELF relocation result for actual exported RQTexture/ES2Texture vtables; not a claim about a real loaded process or installed object.'))
 inherited=[b.WS/n for n in('work/project-study-20261209/study/cache/native-upload-chain/curated.json','work/project-study-20261209/study/cache/native-upload-chain/proof-v2.json','work/project-study-20261209/study/cache/native-caps-discovery/curated.json','work/engine-upgrade-20261208/assets/material-bindings-report.json','work/engine-late-20261208/validation/qualification/sampler-component-independent-qualification.json','work/engine-late-20261208/validation/qualification/sampler-bridge-independent-qualification.json','work/crmp-mobile-rebase-20261206/client/revc-android/native/src/fakerw/rwplcore.h')]
 bindings=pin(b.WS/'work/engine-upgrade-20261208/assets/material-bindings-report.json');material=json.loads((b.WS/bindings['path']).read_text(encoding='utf-8-sig'));assert material['allReferencesFilterMode6_LINEARMIPLINEAR']and material['textureReferences']==1748
 rows={}
 for abi,pinGame in b.PINS.items():
  assert proof['ABIs'][abi]['GameSHA256']==rw['ABIs'][abi]['GameSHA256']==pinGame
  cases=load('cases-'+abi+'-v1.json')['cases'];rwc=load('rw-cases-'+abi+'-v1.json')['cases'];assert len(cases)==38 and len(rwc)==32
  rows[abi]=dict(GameSHA256=pinGame,newIndependentSamplerFixtures=38,newRenderWareCallerFixtures=32,newAnisotropyTransitionGroups=2,transitionSetterRequests=7,GLRecorderOnly=True,
   ownerOffsets={'hasMips':'0x10','wrapS':'0x18','wrapT':'0x1c','mipMode':'0x20','anisoMode':'0x24','GLid':'0x30'}if abi=='arm64-v8a'else{'hasMips':'0xc','wrapS':'0x14','wrapT':'0x18','mipMode':'0x1c','anisoMode':'0x20','GLid':'0x28'},
   legacyAnisoGate='0x811df4'if abi=='arm64-v8a'else'0x65d538',legacyGraphicsSettingOffset=policy['ABIs'][abi]['MobileSettingsQualityFieldOffset'],
   ownedQualifiedMINReturnPC='0x265910'if abi=='arm64-v8a'else'0x1d03d0',RWFilterMap=policy['ABIs'][abi]['filterMappingTable'])
 matrix={
  'mipPayloadToOwner':{'status':'inherited-static-and-prior-finite-evidence','rule':'Original Game CreateRaster passes hasMips=(native mipCount>1); owner flag and raw payload availability are distinct from serialized material filter.'},
  'minMag':{'status':'inherited-frozen-native-transport','mapping':{'RQ0':['GL_LINEAR','GL_LINEAR'],'RQ1':['GL_LINEAR_MIPMAP_NEAREST','GL_LINEAR'],'RQ2':['GL_LINEAR_MIPMAP_LINEAR','GL_LINEAR']},'hasMipsForcesRQMode2':True,'cacheRepeatSuppressesCommand':True},
  'wrap':{'status':'new-finite-native-owner-queue-consumer','mapping':{'RQ0':'GL_REPEAT','RQ1':'GL_CLAMP_TO_EDGE'},'axesIndependentAtRQSetter':True,'testedNativeConsumerScratchUnit':5},
  'rwCaller':{'status':'new-finite-native-caller-to-recorded-virtual-boundaries','states':{'9':'No hasMips -> no mip setter; otherwise table0/0/1/1/2/2 with raster sign-bit guard','2':'Stores addressing U/V','1':'On raster change uses addressU==3 as clamp; sends identical S/T to RQ wrap in tested path'},'allPipelinesProven':False},
  'nativeAniso':{'status':'new-finite-native-through-legacy-tail','capabilityByte':7,'mode0':2.0,'mode1BeforeLegacyGate':4.0,'quality2WithMAXgt4':'min(MAX,8)','quality3WithMAXgt4':'min(MAX,16)','queryOnlyForInput4AndQuality2or3':True,'MAXle4KeepsRequest4':True,'queryIsGLGetIntegerv':True},
  'ownedAniso':{'status':'existing-frozen-source-and-receipts-bound-to-current-scene-library','eligibleBoundary':'Exact native MIN caller only','target':'min(floatMAX,4), only if current object aniso is lower','exactExtensionToken':True,'currentEGLRequired':True,'ES3BoundSamplerRejected':True,'installedOrActiveOnPhone':'UNKNOWN'},
  'persistence':{'status':'new-finite-local-aniso-transitions-plus-frozen-owned-source','nativeMode1to0to1AtQuality3MAX16':[16.0,2.0,16.0],'cap0StillUpdatesDesiredCache':True,'cap0to1WithUnchangedModeDoesNotRequeueLocally':True,'bridgeDisableRestoresOldTextureAniso':False,'actualContextResetOrchestration':'UNKNOWN'},
  'currentSelectedModels':{'status':'inherited-asset-audit-not-GPU-readback','models':94,'textureReferences':1748,'allSerializedFilterMode6':True,'evidence':bindings}}
 b.save('matrix.json',dict(schema='rrp-sampler-contract-matrix-v1',ABIs=rows,contracts=matrix))
 canonical=['pinned-inputs.json','native-arm64-v8a.json','native-armeabi-v7a.json','policy-static-v2.json','virtual-table-bindings.json','proof-v1.json','cases-arm64-v8a-v1.json','cases-armeabi-v7a-v1.json','rw-policy-proof-v1.json','rw-cases-arm64-v8a-v1.json','rw-cases-armeabi-v7a-v1.json','cache-transitions-v1.json','primary-sources.json','matrix.json','RULES.ru.txt']
 result=dict(schema='rrp-sampler-study-curated-v1',createdUTC=datetime.now(timezone.utc).isoformat(),status='sealed-readonly-study-with-scoped-limits',APK=pin(apk),ABIs=rows,canonicalEvidence=[pin(OUT/n)for n in canonical],inheritedEvidence=[pin(p)for p in inherited],sourceFiles=[pin(p)for p in sorted(OUT.glob('*.py'))],
  scopedCorrections=[{'path':'edges-armeabi-v7a.json','note':'Exploratory mixed-mode/wrong-range disassembly is not canonical. policy-static-v2.json has exact Thumb entry, ARM branch/gate and helpers. Vtable data was separately extracted to canonical virtual-table-bindings.json.'},{'claim':'native4 request with MAX2','note':'EXT anisotropy explicitly permits implementation clamp above MAX. This alone is not GL_INVALID_VALUE proof.'},{'claim':'GameBridgeEnabled:false disables sampler','note':'Frozen scene_dispatch invokes sampler install separately; general enabled/install returns OR of components. Individual active status remains required.'}],
  priorities=[{'priority':1,'action':'On a separately authorized physical test, capture exact nativeSampler individual status, actual context/extensions/MAX and draw-time texture/sampler binding on used units. Do not equate unit5 recorder with draw sampling.'},{'priority':2,'action':'Before future asset import, validate complete mip payload, NPOT profile and intended filter/addressing against current caller/setter behavior. Avoid blanket sampler overrides on UI/pixel art/UV mirror materials.'},{'priority':3,'action':'If future quality work needs a unified policy, first resolve all aniso callers, initial cache/late installation/recreation order and native legacy versus owned write order. Current evidence does not justify production patching.'}],
  unknowns=['Actual Android hooks/module namespace/resolved GOT owners and nativeSampler.active','Real EGL context, driver extensions/limits, object mip completeness, draw sampler objects and GPU filtering/performance','All indirect/native sampler callers, initial aniso request chooser and other render pipelines','Context loss/reinitialization, owner cache reset and complete texture state lifetime','Consumer of emu_TrilinearEnabled beyond its proven setter; conservative direct scan is not a no-use proof'],
  noProductionOrRuntimeMutation=True,previousSealedScopesModified=False,testsRerunFromFrozenSamplerSuite=False,actualGLDriverOrAndroidGameExecutedByThisScope=False,
  scopeBoundary='Inherited qualification includes older independent host lab/ANGLE evidence, not reproduced here and not promoted to current phone/native activation. New fixtures are CPU-only actual ARM instructions with explicit GL recorder boundaries.')
 b.save('curated.json',result)
 # Manifest is append-only. Other root publication/archive receipts are separate.
 files=[pin(p)for p in sorted(OUT.iterdir())if p.is_file()and p.name!='HANDOFF.json']
 b.save('HANDOFF.json',dict(schema='rrp-sampler-study-file-seal-v1',createdUTC=datetime.now(timezone.utc).isoformat(),files=files,totalBytes=sum(p['bytes']for p in files),maxPublicFileBytes=max(p['bytes']for p in files),productionModified=False))
if __name__=='__main__':main()
