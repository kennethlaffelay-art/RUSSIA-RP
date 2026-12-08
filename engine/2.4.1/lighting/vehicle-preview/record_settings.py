from pathlib import Path
import hashlib,json,math
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 data=json.loads((ROOT/'dataset-manifest.json').read_text('utf8'));build=json.loads((ROOT/'build-report.json').read_text('utf8'))
 length=math.sqrt(.3*.3+.5*.5+.85*.85)
 doc={'schema':'rrp-real-vehicle-comparison-settings-v1','model':data['displayName'],'modelFile':data['model'],'existingGameID':411,
  'datasetSHA256':build['datasetSHA256'],'binarySHA256':build['binarySHA256'],'DFF_SHA256':data['DFF_SHA256'],
  'before':'Exact captured Game/MP flags0x2062 quality3 shader, vertex directional/specular/environment math.',
  'after':'Same captured family transformed by qualified owned makeLightingCandidate then root improveNormalMatrix.',
  'sameGeometryTexturesMatricesCameraAndLightsInBoth':True,'viewport':[640,480],'projection':{'type':'perspective','verticalFOVDegrees':40,'near':.1,'far':100},
  'cameraTarget':[0,-.027,.54],'cameraUp':[0,0,1],'views':[{'index':0,'eye':[6,-8,3.8]},{'index':1,'eye':[-6,8,3.8]},{'index':2,'eye':[9,-12,5.7]}],
  'daylight':{'ambient':[.38,.4,.46],'directionalColor':[.8,.77,.7],'direction':[-.3/length,-.5/length,.85/length],'materialEmissive':[0,0,0],'GlobalColor':[1,1,1,1]},
  'materialMapping':{'MaterialAmbientRGB':'authored RGBA.rgb/255 * authored surface ambient','MaterialAmbientAlpha':'authored RGBA.a/255','MaterialDiffuseRGB':'authored RGBA.rgb/255 * authored surface diffuse',
   'EnvMapCoefficient':.15,'envCoefficientIsControlledLaboratoryValueNotClaimedNativePluginReconstruction':True,'paintRemapMarkers':'Original authored material RGBA retained; runtime vehicle palette replacement not emulated.'},
  'environment':{'type':'procedural neutral studio fallback','width':128,'height':128,'sameInBoth':True,'actualGameEnvironmentCapture':False,'definition':'Exact deterministic integer RGBA formula in pinned vehicle_fixture.cpp; gradient plus one soft bright strip.'},
  'textureSampling':{'source':'Exact original TEXDB encoded level0, CPU decoded via Pillow','minification':'GL_LINEAR','magnification':'GL_LINEAR','UVAddressing':'Serialized DFF U/V mode; WRAP/MIRROR/CLAMP mapped to GLES; border4 approximated by clamp','rowFlipApplied':False,'mipComparisonIncluded':False},
  'rasterState':{'culling':'disabled explicit two-sided resource preview','opaqueDepthWrite':True,'transparentDepthWrite':False,'transparentSort':'batch centroid back-to-front','blend':'SRC_ALPHA / ONE_MINUS_SRC_ALPHA RGB, ONE / ONE_MINUS_SRC_ALPHA A','nativeAlphaTestThresholdClaimed':False},
  'runtimeWheelCloningEmulated':False,'encodedWheelFrames':[a for a in data['renderedAtomics']if a['frameName']=='wheel'],
  'omittedLowDetailAtomics':data['omittedAtomics'],'omittedProtectedLampBatches':data['omittedMaterialBatches'],
  'completeGameCarRenderingClaimed':False,'standaloneResourcePreviewOnly':True,'physicalPhoneTested':False}
 (ROOT/'comparison-settings.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'comparisonSettingsSHA256':sha(ROOT/'comparison-settings.json'),'encodedWheelAtomics':len(doc['encodedWheelFrames']),'omittedProtectedLampBatches':len(doc['omittedProtectedLampBatches'])}))
if __name__=='__main__':main()
