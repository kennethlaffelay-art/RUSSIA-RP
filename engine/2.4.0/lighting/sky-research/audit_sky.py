"""Read-only pinned mobile native sky/timecycle/RQ dataflow evidence."""
from pathlib import Path
import hashlib, importlib.util, json, re, sys, zipfile
sys.dont_write_bytecode = True
ROOT=Path(__file__).resolve().parent
WS=ROOT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_sky_inventory',ROOT.parent/'world-boundary-research/audit_boundary.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
    assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
    report={'schema':'rrp-native-sky-research-v1','baseAPK_SHA256':sha(apk.read_bytes()),'hooksInstalled':0,'nativeCodeLoaded':False,'productionModified':False,'abis':{}}
    with zipfile.ZipFile(apk) as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');e=base.audit.ELF(data)
            selected=[s for s in e.symbols if s['section'] and re.search(r'(?:CTimeCycle|CColourSet|CClouds|CCoronas|Sky|sky|Horizon|SunAndMoon|Timecyc|Cloud)',s['name'])]
            names=[s['name'] for s in selected if s['type']==2 and s['size']]
            names += ['_Z4IdlePvb','_Z11RenderSceneb','_Z13Render2dStuffv','_ZN7CClouds6RenderEv',
                      '_Z13RenderEffectsv','_Z28SetLightsWithTimeOfDayColourP7RpWorld','_ZN5CGame7ProcessEv',
                      '_ZN13CBrightLights23RenderOutGeometryBufferEv','_ZN12RenderBuffer19RenderStuffInBufferEv',
                      '_Z15RwIm3DTransformP18RxObjSpace3DVertexjP11RwMatrixTagj',
                      '_Z28RwIm3DRenderIndexedPrimitive15RwPrimitiveTypePti',
                      '_ZN7CSprite17FlushSpriteBufferEv','_ZN9CSprite2d18RenderVertexBufferEv',
                      '_Z11emu_glBeginj','_Z9emu_glEndv','_Z15emu_glColor4ubvPKh','_Z15emu_glVertex3fvPKf',
                      '_ZN9EmuShader12AssignShaderEb','_Z17emu_glEndInternalv',
                      '_Z25RQ_Command_rqSelectShaderRPc','_Z24RQ_Command_rqDrawIndexedRPc',
                      '_Z21RQ_Command_rqVertexC3RPc','_Z21RQ_Command_rqVertexC4RPc','_Z20emu_glColor4ubhhhh',
                      '_Z15emu_glColor4ubhhhh','_Z11emu_glColor4fffff']
            _,inventory=base.inventory(data,list(dict.fromkeys(names)))
            report['abis'][abi]={'gameSHA256':sha(data),'symbols':selected,'functions':inventory['functions']}
            print(json.dumps({'abi':abi,'selectedSymbols':len(selected),'functions':len(inventory['functions']),
                              'names':[n for n in names if any(t in n for t in ('Render','Sky','Draw'))]}),flush=True)
    (ROOT/'native-sky-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
