"""Seal actual OFF host-GPU evidence and exact unchanged helper provenance."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'sha256':sha(b),'bytes':len(b)}
def verify(d):
 p=W/d['path'];assert bind(p)==d;return p
def main():
 gpu=H/'gpu-oracle-v4.json';d=json.loads(gpu.read_text());assert sha(gpu.read_bytes())=='fcd78022d44afdd210220cfe22b31dda83f2136af906c899142d24930c9e9754'
 narrow=H/'spatial-witness-v4.json';n=json.loads(narrow.read_text());assert sha(narrow.read_bytes())=='35810c0048e8fccf477f603e7bbed763fbe60c9de3fcb1bb752836e157be6767'
 assert d['passed']and d['independentScalarPixelComparisons']==617472 and not d['failures']and len(d['profiles'])==12
 assert all(len(p['cases'])==72 for p in d['profiles'])and d['maxRGBErrorByte']<=3
 assert d['disabledNativeRGBAByteExactChecks']==364 and d['V3PointRGBAByteExactChecks']==36 and d['allCaseAlphaByteExact']
 assert n['status']=='passed'and n['allThreeVerticesOutsideCone']and n['interiorConeFullSamples']==60 and n['interiorOutsideConeRGBAExactSamples']==364 and n['interiorMaximumRGBDeltaByte']==40
 source=dict(d['sourceBinding']);source.update(n['sourceBinding'])
 for name,pin in source.items():assert sha((W/name).read_bytes())==pin
 for image in d['witnessArtifacts']:verify(image)
 for image in n['artifactBinding']['images']:verify(image)
 helper_paths=['work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/test_point_gpu.py','work/engine-graphics-20261209/research/world-dynamic-fragment/independent/test_gpu.py','work/engine-graphics-20261209/research/car-preview/render_car.py','work/engine-graphics-20261209/research/car-preview/asset_loader.py','work/engine-late-20261208/sampler/host_egl.py']
 for path in helper_paths:source[path]=sha((W/path).read_bytes())
 old=json.loads((W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/gpu-oracle-v3.json').read_text());assert old['reusedGLHelperSHA256']==source['work/engine-graphics-20261209/research/car-preview/render_car.py']
 source[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 manifest=R/'spot-prototype-v4-manifest.json';m=json.loads(manifest.read_text());assert sha(manifest.read_bytes())=='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8'
 assert all(p['candidate']['vertex']['sha256']==p['parentV3']['vertex']['sha256']for p in m['profiles'])
 result={'schema':'rrp-OFF-spot-v4-independent-qualification-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Actual IntelANGLE hostGLES3 compile/link/uniform metadata and independent scalar pixel oracle for12 OFF laboratory spot+point fragment pairs,72controlled cases each, plus a separate narrow-cone spatial witness. No production/native transport activation.','sourceBinding':source,'artifactBinding':{'hostGPUReport':bind(gpu),'narrowSpatialReport':bind(narrow),'frozenV4Manifest':bind(manifest),'readme':bind(H/'README.ru.txt'),'witnessImages':d['witnessArtifacts']+n['artifactBinding']['images']},'checks':{'programPairs':12,'controlledCasesPerPair':72,'scalarPixelComparisons':617472,'maxRGBErrorByte':d['maxRGBErrorByte'],'RGBToleranceByte':3.,'alphaOracleToleranceByte':1.1,'alphaAllCasesByteExact':True,'disabledNativeRGBAByteExactChecks':364,'V3PointRGBAByteExactChecks':36,'sunMaskedChecks':12,'fragmentUniformVectorsConservativeMinMax':[13,15],'newActiveUniformsExactlyFourVec4':True,'nativeAttributesAndExistingUniformMetadataPreserved':True,'vertexSourcesByteExactToV3':True,'allThreeVerticesOutsideNarrowCone':True,'narrowInteriorFullyIlluminatedPixels':60,'narrowExteriorNativeRGBAExactPixels':364,'narrowInteriorRGBDeltaMaximumByte':40,'controlledPNGsVisuallyInspected':True},'actualGLVersion':d['actualGLVersion'],'renderer':d['renderer'],'actualHostGPU':True,'actualAndroidDriver':False,'actualGame':False,'physicalPhoneOrARMGPU':False,'runtimeEnabled':False,'nativeHookInstalled':False,'nativeUniformTransportProven':False,'newUniformsLaboratoryOnly':True,'ownedGLContextsClosed':True,'limits':['Controlled CCW planar geometry, explicit finite LAB-owned data and RGBA8 readback; not real Game geometry, live headlights, physical phone or FPS.','Only the current IntelANGLE hostGLES3 driver is qualified here. Android software GLES2 evidence, if available, is separate and not silently combined.','Four new vec4uniforms have no qualified native ID/cache/queue or typed per-object producer/lifetime. This is not a completed native headlight port.','The host finite/integer validator covers the four new LAB uniforms. Deliberate malformed shader-gate probes bypass it; GLSL .001mask tolerance accepts fractional.0005 aspoint0, so no universal fractional/nonfinite rejection claim.','Smoothstep cone and per-fragment radial attenuation differ from native kind1 object-centre laws. Raw source RGB must not be confused with already attenuated/cone-weighted native values.','No shadows, cookie maps, occlusion, volumetric/PBR renderer, published-source changes or main client installation. PNGs are scientific readback witnesses; narrow256PNG repeats64pixels4x with nearest filtering.']}
 target=H/'spot-v4-independent-qualification.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps(bind(target)))
if __name__=='__main__':main()
