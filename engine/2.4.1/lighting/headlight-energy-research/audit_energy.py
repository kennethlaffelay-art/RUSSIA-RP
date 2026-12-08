"""Read-only exact native point-light energy and material handoff inventory."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
s=importlib.util.spec_from_file_location('rrp_energy_static',ROOT.parent/'world-boundary-research/audit_boundary.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    out={'schema':'rrp-native-point-light-energy-static-v1','hooksInstalled':0,'productionModified':False,'ABIs':{}}
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');e=base.audit.ELF(data)
            selected=[s for s in e.symbols if s['section']and any(t in s['name']for t in ('ExtraDirectionalLight','LightsAffectingObject','ExtraDir','SetAmbient','SetDirColours','SetLightsWith','SetupLighting','LightDiffuse','LightColor','LightingFlags'))]
            names=[s['name']for s in selected if s['type']==2 and s['size']]
            names+=['_ZN12CPointLights29GenerateLightsAffectingObjectEPK7CVectorPfP7CEntity','_ZN12CPointLights9NumLightsE',
                    '_Z8GetLightj','_Z14GetLightByType12EmuLightTypej','_Z19SetLightToTypeIndexP8EmuLightj',
                    '_Z36SetLightColoursForPedsCarsAndObjectsf','_Z22GetMobileEffectSettingv',
                    '_Z33_rwOpenGLLightsGlobalLightsEnable11RpLightFlag','_Z40_rxOpenGLDefaultAllInOneAtomicLightingCBPv',
                    '_Z13emu_glLightfvjjPKf','_Z21_rwOpenGLLightsEnablei',
                    '_ZN9EmuShader23ReevaluateLightingFlagsEb','_ZN9EmuShader6SelectEb','_Z25RQ_Command_rqSelectShaderRPc']
            _,inventory=base.inventory(data,names)
            out['ABIs'][abi]={'GameSHA256':sha(data),'symbols':selected,'functions':inventory['functions']}
            print(json.dumps({'abi':abi,'functions':[(n,hex(f['address']),f['size'])for n,f in inventory['functions'].items()if any(t in n for t in ('ExtraDirectional','LightsAffecting'))]}))
    (ROOT/'energy-static-proof.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
