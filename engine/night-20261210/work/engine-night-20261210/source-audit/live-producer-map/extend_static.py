"""Bounded new camera/matrix/frame static joins; never execute native code."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];HELPER=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_RO_new_matrix_camera',HELPER);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'native-static-camera-matrix-frame-joins-v1','codeExecuted':False,'GLOrADBCalls':0,'ABIs':{}}
 for abi in('arm64-v8a','armeabi-v7a'):
  path=W/'work/interior-native-audit'/abi/'libGame.so';raw=path.read_bytes();e=base.audit.ELF(raw);relocations={}
  for section in e.sections:
   if section['type']not in(4,9):continue
   for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
    address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);index=info>>(32 if e.bits==64 else 8)
    if index<len(e.symbols):relocations[address]=e.symbols[index]['name']
  data=[s for s in e.symbols if s['section']and s['type']==1 and any(x in s['name']for x in('FrameCounter','CameraPos','Matrix','RenderQueue','RQShader','activeShader','currentShader','threadID','ThreadID','ThreadId'))]
  names=[s['name']for s in e.symbols if s['section']and s['type']==2 and s['size']<=8192 and(any(t in s['name']for t in('emu_glLoadMatrix','emu_glMultMatrix','emu_glMatrixMode','emu_glGetFloatv','RQ_CheckThread','ES2Shader22InitializeAfterCompile','emu_Update','RenderQueueThread','RenderThread','emu_GetModel','emu_GetView','emu_GetProjection','_rwOpenGLCameraBeginUpdate','CRenderer19ConstructRenderList')))]
  _,inventory=base.inventory(raw,names);out['ABIs'][abi]={'GameSHA256':sha(raw),'candidateData':data,'selectedNewFunctions':inventory['functions'],'relevantRelocations':{hex(a):n for a,n in relocations.items()if any(t in n for t in('NumLights','CameraPos','FrameCounter','Matrix','RenderQueue','activeShader'))}}
 out['sourceBinding']={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__),HELPER,R/'native-inventory.json')};target=R/'camera-matrix-frame.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'SHA256':sha(target.read_bytes()),'ABIs':{a:{'newFunctions':[(n,s['size'])for n,s in v['selectedNewFunctions'].items()],'data':v['candidateData']}for a,v in out['ABIs'].items()}}))
if __name__=='__main__':main()
