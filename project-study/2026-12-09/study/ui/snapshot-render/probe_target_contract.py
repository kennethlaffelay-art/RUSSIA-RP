"""Finite CRenderTarget Begin/End bookkeeping with opaque recorder handles.

No real camera/raster/texture/GL/world is created or invoked. Original selected
native instructions execute only in Unicorn guest state; each graphics API is
an explicit recording stub. This is not a renderer/scene simulation.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
inspect=load('rrp_target_static',OUT/'inspect_snapshot_render.py');q=inspect.q
vm=load('rrp_target_guest_memory',OUT.parent/'native-ui-thread/probe_snapshot_queue.py')
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R
BEGIN='_ZN13CRenderTarget5BeginEiiP6RwRGBAb';ENDMETHOD='_ZN13CRenderTarget3EndEv'
CAM=0x7000000;OLDDEPTH=0x7001000;NEWDEPTH=0x7002000;COLORRASTER=0x7003000;TEXTURE=0x7004000;LIGHT=0x7005000;WORLD=0x7006000;MAINCAM=0x7007000;COLOR=0x7008000;STACK=0x7400000;END=0x7600000;GAMEBASE=0x2000000
class Fixture(vm.Fixture):
 def __init__(self,e,case):
  self.e=e;self.case=case;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);self.pages=set();self.events=[];self.count=0;self.phase=''
  self.rel,self.addends,self.imports=inspect.a.addresses(e,e.data);self.methods={n:e.by_name[n]for n in(BEGIN,ENDMETHOD)};self.ranges=[(v['address'],v['address']+v['size'])for v in self.methods.values()]
  self.fnptr={};pointerNames=('RwRasterCreate','RwRasterDestroy','RwCameraBeginUpdate','RwRenderStateSet')
  for i,name in enumerate(pointerNames):
   at=0x7700000+i*0x100;slot=0x7800000+i*16;self.fnptr[at]=name;self.write(slot,struct.pack('<Q',at))
   for got,n in self.rel.items():
    if n==name:self.write(got,struct.pack('<Q',slot))
  self.globals={s['name']:s['address']for s in e.symbols if s['section']and s['type']==1 and ('CRenderTarget'in s['name']or s['name']in('Scene','g_libGTASA'))}
  for got,n in self.rel.items():
   if n in self.globals:self.write(got,struct.pack('<Q',self.globals[n]))
  self.set('_ZN13CRenderTarget9m_pCameraE',CAM,'Q');self.set('_ZN13CRenderTarget8m_pLightE',LIGHT,'Q')
  self.set('_ZN13CRenderTarget9m_zBufferE',OLDDEPTH,'Q');self.set('_ZN13CRenderTarget13m_zBufferSizeE',case.get('oldWidth',256),'I')
  self.set('_ZN13CRenderTarget8m_bReadyE',0 if case.get('notReady')else 1,'B');self.set('_ZN13CRenderTarget13m_bSucessfullE',1 if case.get('priorSuccess')else 0,'B')
  self.write(self.globals['Scene'],struct.pack('<QQ',WORLD,MAINCAM));self.set('g_libGTASA',GAMEBASE,'Q')
  self.write(CAM,b'\0'*0x100);self.write(CAM+0x88,struct.pack('<Q',OLDDEPTH));self.write(COLOR,b'\x11\x22\x33\x00')
  self.write(END,b'\x1f\x20\x03\xd5');self.u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,self.miss);self.u.hook_add(UC_HOOK_CODE,self.hook)
 def set(self,n,v,fmt):self.write(self.globals[n],struct.pack('<'+fmt,v))
 def get(self,n,fmt):return struct.unpack('<'+fmt,self.read(self.globals[n],struct.calcsize(fmt)))[0]
 def hook(self,u,pc,size,user):
  self.count+=1;n=self.imports.get(pc)or self.fnptr.get(pc)
  if any(lo<=pc<hi for lo,hi in self.ranges):return
  if n=='RwRasterCreate':
   width,height,depth,flags=(self.arg(i)&0xffffffff for i in range(4));isDepth=flags==1
   assert (depth,flags)in((0,1),(32,0x505))
   result=0 if isDepth and self.case.get('depthAllocFails')or not isDepth and self.case.get('colorAllocFails')else NEWDEPTH if isDepth else COLORRASTER
   self.events.append({'boundary':'RwRasterCreate-recording-stub','width':width,'height':height,'depth':depth,'flags':hex(flags),'opaqueResult':hex(result)});self.ret(result);return
  if n=='RwRasterDestroy':self.events.append({'boundary':'RwRasterDestroy-recording-stub','opaqueRaster':hex(self.arg(0))});self.ret(1);return
  if n=='RwCameraBeginUpdate':
   assert self.arg(0)==CAM;result=0 if self.case.get('beginUpdateFails')else CAM
   self.events.append({'boundary':'RwCameraBeginUpdate-recording-stub','opaqueCamera':hex(self.arg(0)),'controlledSuccess':bool(result)});self.ret(result);return
  if n=='RwRenderStateSet':self.events.append({'boundary':'RwRenderStateSet-recording-stub','state':self.arg(0),'value':self.arg(1)});self.ret(1);return
  if n=='_ZN18CVisibilityPlugins19SetRenderWareCameraEP8RwCamera':
   assert self.arg(0)==CAM;self.events.append({'boundary':'SetRenderWareCamera-body-not-executed','opaqueCamera':hex(self.arg(0))});self.ret();return
  if n=='_Z13RwCameraClearP8RwCameraP6RwRGBAi':
   assert self.arg(0)==CAM and self.arg(2)==3
   self.events.append({'boundary':'RwCameraClear-recording-stub','RGBABytes':list(self.read(self.arg(1),4)),'flags':self.arg(2)});self.ret(CAM);return
  if n in('_Z15RpWorldAddLightP7RpWorldP7RpLight','_Z18RpWorldRemoveLightP7RpWorldP7RpLight'):
   assert self.arg(0)==WORLD and self.arg(1)==LIGHT
   self.events.append({'boundary':'world-light-recording-stub','operation':'add'if'Add'in n else'remove'});self.ret(WORLD);return
  if n in('_Z14DefinedState2dv','_Z12DefinedStatev'):self.events.append({'boundary':'DefinedState-body-not-executed','mode':'2d'if'2d'in n else'3d'});self.ret();return
  if n=='_Z17RwCameraEndUpdateP8RwCamera':
   assert self.arg(0)==CAM;self.events.append({'boundary':'RwCameraEndUpdate-recording-stub'});self.ret(CAM);return
  if n=='_Z15RwTextureCreateP8RwRaster':
   raster=self.arg(0);result=TEXTURE if raster else 0
   self.events.append({'boundary':'RwTextureCreate-recording-stub','opaqueRaster':hex(raster),'opaqueResult':hex(result)});self.ret(result);return
  if pc==GAMEBASE+0x274000:
   self.events.append({'boundary':'Game-RwTextureSetName-body-not-executed','opaqueTexture':hex(self.arg(0)),'name':self.cstr(self.arg(1))});self.ret(self.arg(0));return
  raise AssertionError(('unexpected execution boundary',self.case['label'],hex(pc),n))
 def call(self,n,args):
  for i in range(31):self.u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(i)),0)
  self.write(STACK+0xf000,b'\0'*4096);self.u.reg_write(R.UC_ARM64_REG_SP,STACK+0xff00);self.u.reg_write(R.UC_ARM64_REG_X30,END)
  for i,v in enumerate(args):self.u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(i)),v)
  at=self.methods[n]['address'];self.page(at);self.phase=n;self.u.emu_start(at,END,count=2000)
  assert self.u.reg_read(R.UC_ARM64_REG_PC)==END,'instruction bound';return self.arg(0)
 def run(self):
  self.call(BEGIN,[self.case['width'],self.case['height'],COLOR,self.case.get('twoD',0)])
  afterBegin={'cachedDepthWidth':self.get('_ZN13CRenderTarget13m_zBufferSizeE','I'),'depthRaster':hex(self.get('_ZN13CRenderTarget9m_zBufferE','Q')),'cameraColorRaster':hex(struct.unpack('<Q',self.read(CAM+0x80,8))[0]),'cameraDepthRaster':hex(struct.unpack('<Q',self.read(CAM+0x88,8))[0]),'successfulFlag':self.get('_ZN13CRenderTarget13m_bSucessfullE','B')}
  returned=self.call(ENDMETHOD,[])
  creates=[v for v in self.events if v['boundary']=='RwRasterCreate-recording-stub'];depth=[v for v in creates if v['flags']=='0x1']
  names=[v['boundary']for v in self.events]
  if self.case.get('notReady'):assert not self.events and returned==0
  else:
   assert len(depth)==(0 if self.case['oldWidth']==self.case['width']else 1)
   assert len(creates)==1+len(depth)
   assert ('RwCameraEndUpdate-recording-stub'in names)==(not self.case.get('beginUpdateFails',False))
   assert struct.unpack('<Q',self.read(CAM+0x80,8))[0]==0
   assert returned==(0 if self.case.get('colorAllocFails')else TEXTURE)
   assert [v['operation']for v in self.events if v['boundary']=='world-light-recording-stub']==([]if self.case.get('beginUpdateFails')else['add','remove'])
   if self.case['oldWidth']==self.case['width']:assert afterBegin['depthRaster']==hex(OLDDEPTH)
  assert struct.unpack('<Q',self.read(self.globals['Scene']+8,8))[0]==MAINCAM
  return {'fixture':self.case,'events':self.events,'afterBegin':afterBegin,'EndOpaqueReturn':hex(returned),'afterEndColorRaster':hex(struct.unpack('<Q',self.read(CAM+0x80,8))[0]),'SceneCameraFieldUnchanged':True,'mappedBytes':len(self.pages)*4096,'instructionsIncludingRecorders':self.count,'passed':True}
def main():
 prior=json.loads((OUT/'snapshot-render-static.json').read_text('utf8'))['libraries']['arm64-v8a/libmultiplayer.so'];path=inspect.W/prior['existingELF']['path'];assert q.pin(path)['sha256']==prior['sha256']
 cases=[{'label':'not-ready','width':512,'height':512,'notReady':True},
 {'label':'same-width-square','oldWidth':256,'oldDepthDimensions':[256,256],'width':256,'height':256},
 {'label':'same-width-ped-height','oldWidth':256,'oldDepthDimensions':[256,256],'width':256,'height':512},
 {'label':'changed-width-square','oldWidth':256,'oldDepthDimensions':[256,256],'width':512,'height':512},
 {'label':'changed-width-ped','oldWidth':512,'oldDepthDimensions':[512,512],'width':256,'height':512},
 {'label':'depth-allocation-fails','oldWidth':256,'width':512,'height':512,'depthAllocFails':True},
 {'label':'begin-update-fails','oldWidth':256,'width':512,'height':512,'beginUpdateFails':True},
 {'label':'color-allocation-and-update-fail','oldWidth':256,'width':512,'height':512,'colorAllocFails':True,'beginUpdateFails':True},
 {'label':'two-dimensional-state','oldWidth':256,'width':256,'height':256,'twoD':1}]
 with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:e=q.b.m.ELF(mm);rows=[Fixture(e,c).run()for c in cases]
 report={'schema':'rrp-offscreen-target-bookkeeping-finite-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'arm64-v8a','MPSHA256':prior['sha256'],'RealCameraRasterTextureOrGLCreated':False,'GameOrAndroidExecuted':False,'cases':rows,'passed':True,
 'findings':['Begin uses m_zBufferSize as a width-only key; a changed requested height with the same width does not request a new depth raster in these instructions. No previous-height field is inspected.',
 'A controlled failed BeginUpdate suppresses world-light add/remove and camera EndUpdate, but End still requests a texture from the color raster when ready is true.',
 'End clears the offscreen camera color-raster field. Neither selected method reads/writes the Scene camera field or requests SetRenderWareCamera with a saved/main camera.',
 'The opaque return handle is not proof of valid GPU pixels or completed rendering.'],
 'limits':['Every camera/raster/texture/world/render-state operation is an explicit recorder with controlled return handles. No graphics resource exists; this is selected native bookkeeping, not a graphics API implementation.',
 'oldDepthDimensions is fixture metadata tied to the initializer static request; actual framebuffer completeness and underlying driver behavior are not tested.',
 'Scene camera field remaining unchanged is distinct from restoring CVisibilityPlugins internal camera globals; that Game method body is not executed here.',
 'Null texture naming and allocation failure paths are recorded before Game naming body. The fixture does not establish crash behavior or a complete allocation/exception recovery policy.',
 'ARM32 target methods are statically pinned but not executed by this fixture.'],
 'scriptPin':q.pin(Path(__file__))}
 p=OUT/'target-bookkeeping-finite-v1.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'cases':len(rows),'maxMappedBytes':max(v['mappedBytes']for v in rows),'passed':True}))
if __name__=='__main__':main()
