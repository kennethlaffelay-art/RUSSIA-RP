"""Read-only exact native sky role/pipeline/flag inventory, no installed hooks."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[4];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sky_role_asm',OLD/'lighting/world-boundary-research/audit_boundary.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-evening-native-sky-role-static-v1','installedHooks':0,'physicalGameFrameVerified':False,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');e=base.audit.ELF(data)
   terms=('Im3D','Reevaluate','emu_glEnable','emu_glDisable','curShaderState','vertexAttrib','VertexAttrib','emu_glColor4','emu_glVertex3','emu_glTexCoord2','emu_glBegin','emu_glEnd','emu_glMatrix','emu_glLoadMatrix','emu_glLoadIdentity','RenderState','RwDevice','OpenGLDevice')
   symbols=[s for s in e.symbols if s['section']and any(t in s['name']for t in terms)]
   names=[s['name']for s in symbols if s['type']==2 and s['size']]
   names+=['_ZN7CClouds14RenderSkyPolysEv','_ZN13CBrightLights23RenderOutGeometryBufferEv','_ZN9EmuShader12AssignShaderEb','_Z16RwRenderStateSet13RwRenderStatePv']
   _,inv=base.inventory(data,names)
   out['ABIs'][abi]={'GameSHA256':sha(data),'symbols':symbols,'functions':inv['functions']}
   print(json.dumps({'abi':abi,'symbols':symbols,'EmuFunctions':[n for n in names if'EmuShader'in n]}),flush=True)
 (ROOT/'role-static-proof.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
