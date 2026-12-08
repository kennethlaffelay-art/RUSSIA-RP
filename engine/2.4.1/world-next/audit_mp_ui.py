"""Read-only MP UI render paths relevant to a future physical HUD lease.
Import lists and RenderWare pointer names are not a proof of runtime ordering.
Draw-command/vtable callbacks remain explicit unclosed indirect-call surfaces.
"""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_ui_native_reader',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
NAMES=['_ZN12ImGuiWrapper6renderEv','_ZN12ImGuiWrapper14renderDrawDataEP10ImDrawData','_ZN12ImGuiWrapper16setupRenderStateEP10ImDrawData','_Z14SetScissorRectPv']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-mp-ui-indirect-path-audit-v1','installedHooks':0,'physicalHUDExclusionProven':False,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libmultiplayer.so');e,r=base.b.inventory(raw,NAMES);symbols=[]
   for s in e.symbols:
    if s['name']in('RwRenderStateSet','RwIm2DRenderIndexedPrimitive','RwIm2DRenderPrimitive'):symbols.append(s)
   slots=[]
   for section in e.sections:
    if section['type']not in(4,9):continue
    for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
     dest,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);s=e.symbols[info>>(32 if e.bits==64 else 8)]
     if s['name']in{v['name']for v in symbols}:slots.append({'slot':hex(dest),'symbol':s['name'],'variableAddress':hex(s['address'])})
   gl=[s['name']for s in e.symbols if not s['section']and re.match(r'^(?:gl|egl)[A-Z]',s['name'])]
   literals=sorted({m.group()[:-1].decode()for m in re.finditer(rb'(?:gl|egl)[A-Z][A-Za-z0-9_]{3,48}\x00',raw)})
   indirect={name:[c for c in f['calls']if 'indirectRegister'in c]for name,f in r['functions'].items()}
   out['ABIs'][abi]={'MPSHA256':sha(raw),'functions':r['functions'],'directGLImports':gl,'GLNameLiterals':literals,'RenderWarePointerVariables':symbols,'RenderWarePointerRelocations':slots,'indirectCallsites':indirect,'noDirectImportedGLDrawEntry':not any(s.startswith(('glDrawArrays','glDrawElements'))for s in gl),'limitation':'No direct glDraw import is only an inventory fact. Indirect RenderWare variables, draw-command callbacks, virtual UI methods and eglGetProcAddress remain runtime/call-graph obligations; this audit does not prove that every overlay operation is queued after native ALT copy.'}
   print(json.dumps({'abi':abi,'GLImports':len(gl),'RWPointerVariables':[s['name']for s in symbols],'indirectDrawDataCalls':len(indirect['_ZN12ImGuiWrapper14renderDrawDataEP10ImDrawData'])}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'mp-ui-paths.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
