"""Finite RenderWare policy calls, stopping sampler virtuals at recorded boundaries.
The exact native setters are qualified separately; these fixtures never draw.
"""
import importlib.util,json,struct,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_native_fixture',OUT/'probe_sampler.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a);b=a.b
RW='_Z23_rwOpenGLSetRenderState13RwRenderStatePv';MIP=b.SET[2];SELECT='_ZN10ES2Texture6SelectEj'
class VM(a.VM):
 def __init__(self,data):
  super().__init__(data);self.methods={self.e.by_name[n]['address']&~1:n for n in(MIP,SELECT,a.WRAP)}
  self.state=0x890120 if self.is64 else 0x1af1f4+struct.unpack('<I',b.raw(data,0x1af644,4))[0]
  self.raster=0x3400000;self.rasters=0x3410000;self.filters=0x3420000;self.us=0x3430000;self.vs=0x3440000
  self.alpha=self.e.by_name['_Z16_rwGLHandleBlendP8RwRaster']['address']&~1
  self.enhance=self.e.by_name['_Z25HandleTextureEnhancementsP8RwRaster']['address']&~1
 def hook(self,u,pc,n,_):
  pc&=~1
  if pc in getattr(self,'methods',{}):
   method=self.methods[pc];count=3 if method==a.WRAP else 2
   self.events.append(dict(boundary='sampler-virtual-not-executed',symbol=method,args=[hex(self.arg(i))for i in range(count)],returnPC=hex(u.reg_read(self.lr))));self.ret();return
  if pc in(getattr(self,'alpha',None),getattr(self,'enhance',None)):
   self.events.append(dict(boundary='non-sampler-helper-not-executed',address=hex(pc)));self.ret();return
  super().hook(u,pc,n,_)
 def setup(self,hasmips=1,rasterbyte=0x80):
  self.reset();u=self.u;u.mem_write(self.state,b'\0'*128);u.mem_write(self.raster,b'\0'*512)
  for off,ptr in((8,self.rasters),(0x10 if self.is64 else 0xc,self.filters),(0x18 if self.is64 else 0x10,self.us),(0x20 if self.is64 else 0x14,self.vs)):self.pput(self.state+off,ptr)
  self.pput(self.rasters,self.raster);self.pput(self.raster+0x100,self.tex);self.pput(self.tex,self.e.by_name['_ZTV10ES2Texture']['address']+2*self.ps)
  u.mem_write(self.e.by_name['RasterExtOffset']['address'],struct.pack('<I',0x100));u.mem_write(self.tex+(0x10 if self.is64 else 0xc),bytes([hasmips]));u.mem_write(self.raster+(0x2e if self.is64 else 0x22),bytes([rasterbyte]));u.mem_write(self.raster+0x100+(0x10 if self.is64 else 0xc),struct.pack('<I',0xffffffff))
 def events_for(self,n):return[x for x in self.events if x.get('symbol')==n]
def run(data):
 p=VM(data);rows=[]
 table=[0,0,0,1,1,2,2]
 for mip in(0,1):
  for rasterbyte in(0,0x80):
   for requested in range(1,7):
    p.setup(mip,rasterbyte);p.call(RW,[9,requested]);ev=p.events_for(MIP)
    eff=requested if rasterbyte&0x80 else 1 if requested in(3,4)else 2 if requested in(5,6)else requested
    assert len(ev)==mip,(mip,rasterbyte,requested,ev)
    if mip:assert int(ev[0]['args'][1],16)==table[eff],(ev,eff)
    rows.append(dict(kind='renderstate-filter9',fixtureHasMips=mip,fixtureRasterFlagsByte=hex(rasterbyte),requestedRwFilter=requested,expectedIntermediateRwFilter=eff if mip else None,expectedRQMode=table[eff]if mip else None,samplerBoundary=ev))
 for rwaddress in range(1,5):
  p.setup();p.call(RW,[2,rwaddress]);uv=struct.unpack('<I',bytes(p.u.mem_read(p.us,4)))[0],struct.unpack('<I',bytes(p.u.mem_read(p.vs,4)))[0];assert uv==(rwaddress,rwaddress)
  rows.append(dict(kind='renderstate-address2',requestedRwAddress=rwaddress,storedU=uv[0],storedV=uv[1],noSamplerCallUntilBind=not p.events))
  # Existing current raster is replaced with the fixture raster at bind time.
  p.pput(p.rasters,p.raster+0x400);p.call(RW,[1,p.raster]);ev=p.events_for(a.WRAP);assert len(ev)==1;expect=1 if rwaddress==3 else 0;assert[int(x,16)for x in ev[0]['args'][1:]]==[expect,expect]
  rows.append(dict(kind='renderstate-raster-bind1',requestedRwAddress=rwaddress,expectedRQWrapS=expect,expectedRQWrapT=expect,samplerBoundaries=[x for x in p.events if x.get('boundary')=='sampler-virtual-not-executed'],nonSamplerHelpers=[x for x in p.events if x.get('boundary')=='non-sampler-helper-not-executed']))
 return p,rows
def main():
 report=dict(schema='rrp-renderware-sampler-policy-native-fixtures-v1',status='passed',GLDriverOrAndroidGameExecuted=False,ABIs={})
 with zipfile.ZipFile(b.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in b.PINS.items():
   d=z.read('lib/'+abi+'/libGame.so');assert b.sha(d)==pin;p,rows=run(d);b.save('rw-cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows));report['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows),nativeStateAddress=hex(p.state),unnamedAlphaHelperBoundary=hex(p.alpha))
 report['limits']=['RwRenderState enum labels come from the local donor fakerw header; current binary numeric9/2/1 paths execute unchanged and are the authority for observed policy.','RQ mip/wrap/select virtual calls are recording boundary stubs. The actual RQ setters/GL consumers have separate proofs; these cases establish caller argument selection, not a single combined rendering run.','Raster pointers, plugin offset, mip-presence byte and raster flags are explicit valid guest fixtures, not a claim about current phone objects or every resource.','Unnamed alpha/blend helper and HandleTextureEnhancements are stopped at entry in raster binding fixtures; their rendering/material effects are not tested. No sampler setter is replaced in the separate owner-to-consumer proof.','No claim that all render pipelines call this exact RenderWare state path, or that emu_TrilinearEnabled controls it. Indirect call reachability and later state writes can differ.']
 report['sourceSHA256']=b.sha(Path(__file__).read_bytes());b.save('rw-policy-proof-v1.json',report)
if __name__=='__main__':main()
