"""Bind read-only sky research and exact synthetic native ABI evidence."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name):return json.loads((ROOT/name).read_text())
def main():
    native=load('native-sky-proof.json');sky=load('sky-abi-verification.json');time=load('timecycle-field-verification.json')
    pipeline=load('immediate-pipeline-proof.json');cloud=load('cloud-resource-proof.json');shaders=load('controlled-shader-proof.json')
    assert sky['passed'] and time['passed'] and len(shaders['profiles'])==8
    chains={}
    wanted={'_ZN5CGame7ProcessEv':('CTimeCycle','CClouds','DoSunAndMoon'),
            '_Z4IdlePvb':('Horizon','RenderScene','RenderMotionBlur','Render2dStuff'),
            '_Z29DoRWStuffStartOfFrame_Horizonsssssss':('RenderSkyPolys','RwCameraClear'),
            '_ZN7CClouds14RenderSkyPolysEv':('SetUpOneSkyPoly','RenderOutGeometryBuffer'),
            '_ZN13CBrightLights23RenderOutGeometryBufferEv':('RwIm3D',),
            '_Z9emu_glEndv':('AssignShader','EndInternal'),
            '_Z17emu_glEndInternalv':('RQVertexBuffer','RQSetDescription','RQDrawNonIndexed')}
    for abi,row in native['abis'].items():
        assert row['gameSHA256']==sky['abis'][abi]['gameSHA256']==time['abis'][abi]['gameSHA256']==pipeline['abis'][abi]['gameSHA256']==cloud['abis'][abi]['gameSHA256']
        assert len(sky['abis'][abi]['cases'])==3 and len(time['abis'][abi]['cases'])==6
        assert all(c['passed']for c in sky['abis'][abi]['cases']+time['abis'][abi]['cases'])
        chains[abi]={n:[{'pc':c['pc'],'symbol':c['symbol']}for c in row['functions'][n]['calls']if any(t in c.get('symbol','')for t in tags)]for n,tags in wanted.items()}
    files=[]
    for p in sorted(ROOT.rglob('*')):
        if p.is_file()and p.name!='sky-research-seal.json'and p.suffix in('.py','.cpp','.json','.txt','.glsl','.so'):
            files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
    result={'schema':'rrp-native-sky-research-seal-v1','status':'research-complete-runtime-disabled',
        'baseAPK_SHA256':native['baseAPK_SHA256'],'gameSHA256':{a:r['gameSHA256']for a,r in native['abis'].items()},
        'files':files,'exactCallChains':chains,'actualNativeSkyHelperSyntheticCases':6,
        'actualNativeTimecycleFieldComparisons':144,'cloudTextureCallsPerABI':4,
        'controlledUnlitShaderPairs':8,'actualSkyProgramSelectionProven':False,
        'nativeSkyRGBAAndTopologyProvenInSyntheticMemory':True,
        'fullTimecycleWeatherInterpolationEmulated':False,'completeRxPipelineExecuted':False,
        'actualGLESTestedByThisResearch':False,'actualGameFrameOrPhysicalPhoneVerified':False,
        'worldHUDTransportClosureProven':False,'productionModified':False,'hooksInstalled':0,
        'references':['https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/Clouds.h',
                      'https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/Clouds.cpp',
                      'https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/TimeCycle.h',
                      'https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/Coronas.cpp'],
        'referenceLimit':'Desktop reversed sources supply semantic context only. Mobile addresses/layout/ABI claims are bound to exact pinned Game bytes and synthetic instruction tests.',
        'nextStep':'Owned explicit-role GLES sky fixture with actual authored cloud resources and measured TimeCycle inputs; native integration stays blocked by program identity, queue generation/lifetime and actual ARM scene proof.'}
    out=ROOT/'sky-research-seal.json';out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'files':len(files),'sealSHA256':sha(out.read_bytes()),'productionModified':False}))
if __name__=='__main__':main()
