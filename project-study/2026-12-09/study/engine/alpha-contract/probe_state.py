"""Finite material-alpha, blend classification and depth/alpha consumer leaves.
All emulation and GL API boundaries are recorders; no driver/process is invoked.
"""
from pathlib import Path
import importlib.util,json,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_sampler_vm',OUT.parents[1]/'cache/sampler-policy/probe_sampler.py');sv=importlib.util.module_from_spec(s);s.loader.exec_module(sv)
s=importlib.util.spec_from_file_location('rrp_alpha_state_input',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
MAT='_Z36_rwOpenGLLightsSetMaterialPropertiesPK10RpMaterialj';BLEND='_Z16_rwGLHandleBlendP8RwRaster';FACTOR='_Z20GLFactorFromRQFactor13RQBlendFactor';QBLEND='_Z22RQ_Command_rqBlendFuncRPc';QDEPTH='_Z29RQ_Command_rqEnableDepthWriteRPc';QALPHA='_Z25RQ_Command_rqSetAlphaTestRPc'
class VM(sv.VM):
 def __init__(self,data):
  super().__init__(data);self.phase='';self.syms={x['address']&~1:x['name']for x in self.e.symbols if x['section']and x['type']==2 and x['size']};self.raster=0x3400000;self.entry=0x3410000;self.material=0x3420000;self.body=0x3430000;self.qcom=0x5000000
  self.state=0x890120 if self.is64 else 0x1af1f4+struct.unpack('<I',a.b.raw(data,0x1af644,4))[0]
 def string(self,p):return bytes(self.u.mem_read(p,256)).split(b'\0')[0].decode('ascii')
 def retvalue(self,v):self.u.reg_write(self.regs[0],v);self.ret()
 def hook(self,u,pc,n,_):
  pc&=~1;name=getattr(self,'syms',{}).get(pc)or self.ext.get(pc)
  if getattr(self,'phase','')in('material','blend-helper')and name in('_Z16emu_glMaterialfvjjPKf','_Z12emu_glEnablej','_Z13emu_glDisablej','_Z19emu_glColorMaterialjj'):
   row=dict(boundary='emulation-callee-not-executed',symbol=name,args=[hex(self.arg(i))for i in range(2 if name.endswith('jj')else 1)])
   if name=='_Z16emu_glMaterialfvjjPKf':row.update(args=[hex(self.arg(0)),hex(self.arg(1))],RGBA=list(struct.unpack('<4f',bytes(u.mem_read(self.arg(2),16)))))
   self.events.append(row);self.ret();return
  if pc==getattr(self,'qcom',None):
   bits=u.reg_read(sv.UC_ARM64_REG_S0)if self.is64 else self.arg(1);value=struct.unpack('<f',struct.pack('<I',bits))[0];self.events.append(dict(API='glAlphaFuncQCOM-recording-stub',function=hex(self.arg(0)),reference=value));self.ret();return
  if name=='eglGetProcAddress':
   symbol=self.string(self.arg(0));assert symbol=='glAlphaFuncQCOM';self.events.append(dict(API='eglGetProcAddress-recording-stub',symbol=symbol,resolvedGuestPointer=hex(self.qcom|(0 if self.is64 else 1))));self.retvalue(self.qcom|(0 if self.is64 else 1));return
  if name in('glEnable','glDisable','glDepthMask','glBlendFunc','glBlendFuncSeparate'):
   count=4 if name=='glBlendFuncSeparate'else 2 if name=='glBlendFunc'else 1;self.events.append(dict(API=name,args=[hex(self.arg(i))for i in range(count)]));self.ret();return
  super().hook(u,pc,n,_)
 def consume(self,name,raw):
  self.u.mem_write(self.body,raw);self.pput(self.holder,self.body);events=self.call(name,[self.holder]);assert self.pget(self.holder)==self.body+len(raw);return events
def run(data):
 p=VM(data);u=p.u;rows=[]
 for alpha in(0,128,255):
  for modulate in(0,1):
   for prelit in(0,1):
    p.phase='material';u.mem_write(p.material,b'\0'*64);u.mem_write(p.material+(8 if p.is64 else 4),bytes((96,144,192,alpha)))
    u.mem_write(p.material+(0x18 if p.is64 else 0xc),struct.pack('<f',1.0));u.mem_write(p.material+(0x20 if p.is64 else 0x14),struct.pack('<f',0.75));flags=(0x40 if modulate else 0)|(8 if prelit else 0)
    events=p.call(MAT,[p.material,flags]);diffuse=[e for e in events if e.get('symbol')=='_Z16emu_glMaterialfvjjPKf'and e['args'][1]=='0x1201'];ambient=[e for e in events if e.get('symbol')=='_Z16emu_glMaterialfvjjPKf'and e['args'][1]=='0x1200'];assert len(diffuse)==len(ambient)==1
    expect=alpha/255 if modulate else 1.0;assert abs(diffuse[0]['RGBA'][3]-expect)<1e-6 and abs(ambient[0]['RGBA'][3]-expect)<1e-6
    rows.append(dict(kind='material-alpha-to-emulated-material-boundary',fixtureMaterialAlpha=alpha,geometryModulateBit6=bool(modulate),geometryPrelitBit3=bool(prelit),expectedAmbientAndDiffuseAlpha=expect,events=events))
 for database in(0,1):
  for classification in((0,1,2)if database else(6,8)):
   for vertexoverride in(0,1):
    p.phase='blend-helper';u.mem_write(p.state,b'\0'*128);u.mem_write(p.state+(0x3c if p.is64 else 0x2c),struct.pack('<I',vertexoverride));u.mem_write(p.raster,b'\0'*128);u.mem_write(p.entry,b'\0'*64)
    if database:p.pput(p.raster+(0x38 if p.is64 else 0x2c),p.entry);u.mem_write(p.entry+(0xc if p.is64 else 8),struct.pack('<H',classification<<4))
    else:u.mem_write(p.raster+(0x2e if p.is64 else 0x22),bytes([classification]))
    events=p.call(BLEND,[p.raster]);state={int(e['args'][0],16):e['symbol']=='_Z12emu_glEnablej'for e in events}
    alphaTest=classification!=0 if database else classification!=6;blend=classification==2 if database else classification!=6
    assert state[0xbc0]==alphaTest
    if vertexoverride:assert 0xbe2 not in state
    else:assert state[0xbe2]==blend
    rows.append(dict(kind='raster-alpha-classification-helper',databaseEntry=bool(database),rawClassOrFormat=classification,fixtureVertexAlphaOverride=vertexoverride,expectedAlphaTestRequested=alphaTest,expectedBlendRequested=blend if not vertexoverride else'already-owned-by-vertex-alpha-override',events=events))
 p.phase='consumer';factor=[]
 for mode in range(10):
  p.call(FACTOR,[mode]);value=u.reg_read(p.regs[0]);factor.append(value)
 assert factor==[0,1,0x300,0x301,0x302,0x303,0x304,0x305,0x306,0x307]
 for src,dst in((4,5),(1,5)):
  ev=p.consume(QBLEND,struct.pack('<II',src,dst));assert ev==[dict(API='glBlendFunc',args=[hex(factor[src]),hex(factor[dst])])];rows.append(dict(kind='blend-consumer',RQSource=src,RQDestination=dst,events=ev))
 for enable in(0,1):
  ev=p.consume(QDEPTH,struct.pack('<I',enable));assert ev==[dict(API='glDepthMask',args=[hex(enable)])];rows.append(dict(kind='depth-write-consumer',requested=enable,events=ev))
 for mode,ref in((1,0.25),(4,0.5),(7,0.75),(0,0.0)):
  ev=p.consume(QALPHA,struct.pack('<If',mode,ref));calls=[x for x in ev if x['API']=='glAlphaFuncQCOM-recording-stub']
  if mode:assert len(calls)==1 and calls[0]['function']==hex(0x200+mode)and calls[0]['reference']==ref
  else:assert not calls and any(x['API']=='glDisable'and x['args']==['0xbc0']for x in ev)
  repeated=p.consume(QALPHA,struct.pack('<If',mode,ref));assert not repeated;rows.append(dict(kind='native-QCOM-alpha-test-consumer',requestedMode=mode,reference=ref,events=ev,identicalRepeatSuppressed=True))
 return rows,factor
def main():
 report=dict(schema='rrp-alpha-material-state-leaf-fixtures-v1',status='passed',nativeHostOrGameOrGLExecuted=False,ABIs={})
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   d=z.read('lib/'+abi+'/libGame.so');assert a.sha(d)==pin;rows,factor=run(d);a.save('state-cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows,RQBlendFactorToGL=[hex(x)for x in factor]));report['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows),factorMappingCases=len(factor))
 report['limits']=['Only selected unchanged native leaves execute in guest memory. Materialfv/Enable/Disable/ColorMaterial are emulation-boundary recorders for material and raster helper cases, not the complete pipeline.','GL blend, depth mask and QCOM alpha function are argument recorders. A valid nonnull QCOM function is explicitly supplied; real extension availability and caller capability gating are unproved.','Raster database alpha class and override are assigned controlled fields. No claim these are current values for a particular resource.','Blend function, blend enable, alpha test/discard, depth test and depth write are distinct stages; these leaves do not establish active pass sorting or composed draw state.','Material alpha normalization is proved only for this native material-property setter. Current vehicle/skin/object pipeline selection and GlobalColor/prelight defaults remain unknown.'];report['source']=a.pin(Path(__file__));a.save('state-proof-v1.json',report)
if __name__=='__main__':main()
