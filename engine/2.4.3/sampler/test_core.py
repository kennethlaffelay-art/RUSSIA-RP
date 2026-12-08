"""Actual compiled core, explicit fake GL boundary; no driver claims here."""
from pathlib import Path
import ctypes as C,hashlib,json,math,sys
sys.dont_write_bytecode=True
from core_ffi import *
class Fake:
 def __init__(self,version=b'OpenGL ES 3.0 test',extensions=b'GL_EXT_texture_filter_anisotropic',limit=16.,binding=19,sampler=0,existing=1.,context=123):
  self.calls=[];self.strings=[C.create_string_buffer(x)if x is not None else None for x in(version,extensions)];self.callbacks=[]
  def cb(restype,args,fn):
   v=C.CFUNCTYPE(restype,*args)(fn);self.callbacks.append(v);return ptr(v)
  def original(t,p,v):self.calls.append(['original',t,p,v])
  def parameter(t,p,v):self.calls.append(['set',t,p,float(v)])
  def string(n):
   self.calls.append(['string',n]);s=self.strings[0 if n==0x1f02 else 1];return C.addressof(s)if s is not None else None
  def fl(n,out):self.calls.append(['float',n]);out[0]=limit
  def integer(n,out):self.calls.append(['int',n]);out[0]=binding if n==0x8069 else sampler
  def ctx():self.calls.append(['context']);return context
  def old(t,p,out):self.calls.append(['old',t,p]);out[0]=existing
  self.api=Api(cb(None,[U,U,I],original),cb(None,[U,U,F],parameter),cb(P,[U],string),cb(None,[U,C.POINTER(F)],fl),cb(None,[U,C.POINTER(I)],integer),cb(P,[],ctx),cb(None,[U,U,C.POINTER(F)],old))
def main():
 dll,fn=load();cases=[];checks=0
 def case(name,reason,kwargs=None,args=None,missing=None):
  nonlocal checks
  fake=Fake(**(kwargs or{}));
  if missing:setattr(fake.api,missing,None)
  result=apply(fn,fake.api,**(args or{}));assert REASONS[result.reason]==reason,(name,result.reason,fake.calls);checks+=1
  originals=[x for x in fake.calls if x[0]=='original'];assert len(originals)==(0 if missing=='originalParameteri'else 1);checks+=1
  if originals:assert fake.calls[0][0]=='original';checks+=1
  setters=[x for x in fake.calls if x[0]=='set'];assert len(setters)==(1 if reason=='Applied'else 0);checks+=1
  if setters:assert setters[0][1:3]==[0xde1,0x84fe]and 2<=setters[0][3]<=4;checks+=1
  if reason in('MissingOriginal','Ineligible','MissingApi'):assert len(fake.calls)==len(originals);checks+=1
  if ((kwargs or{}).get('version')or b'').startswith(b'OpenGL ES 2.'):
   assert ['int',0x8919]not in fake.calls;checks+=1
  if reason=='MissingExtension':assert not any(x[0]in('float','int','old')for x in fake.calls);checks+=1
  if reason=='NoContext':assert fake.calls==[originals[0],['context']];checks+=1
  cases.append({'name':name,'passed':True,'reason':reason,'requested':result.requested,'previous':result.previous if math.isfinite(result.previous)else str(result.previous),'calls':fake.calls})
 for v in range(0x2700,0x2704):case('mip-'+hex(v),'Applied',args={'value':v})
 for v in(0x2600,0x2601,-1,0x2704,0x2700ffff):case('nonmip-'+str(v),'Ineligible',args={'value':v})
 for target,pname in((0x8513,0x2801),(0,0x2801),(0xde1,0x2800),(0xde1,0x2802)):case('foreign-'+hex(target)+'-'+hex(pname),'Ineligible',args={'target':target,'pname':pname})
 for n,_ in Api._fields_:case('missing-'+n,'MissingOriginal'if n=='originalParameteri'else'MissingApi',missing=n)
 case('no-context','NoContext',{'context':None})
 for v in(None,b'',b'OpenGL 4.6',b'OpenGL ES-CM 1.1',b'OpenGL ES 1.1',b'OpenGL ES 3',b'OpenGL ES 30.0',b'OpenGL ES 3.x',b'OpenGL ES 3.0garbage',b'OpenGL ES 3.0..',b'OpenGL ES 3.0.',b'OpenGL ES 3.123456789',b'OpenGL ES 3.0.0.0.0.0'):
  case('invalid-version-'+str(v),'InvalidVersion',{'version':v})
 for e in(None,b'',b'GL_EXT_texture_filter_anisotropicX',b'XGL_EXT_texture_filter_anisotropic',b'GL_EXT_texture_filter_anisotropic_foo',b'GL_EXT_other'):
  case('missing-extension-'+str(e),'MissingExtension',{'extensions':e})
 case('extension-length-bound','MissingExtension',{'extensions':b'GL_EXT_texture_filter_anisotropic '+b'X'*65536})
 case('ANGLE-version-patch','Applied',{'version':b'OpenGL ES 3.0.0 (ANGLE 2.1.22762)'})
 for e in(b'GL_EXT_texture_filter_anisotropic',b' GL_EXT_texture_filter_anisotropic ',b'GL_EXT_A GL_EXT_texture_filter_anisotropic GL_EXT_B'):
  case('exact-extension-'+str(e),'Applied',{'extensions':e})
 for limit in(0.,1.,1.999,float('nan'),float('inf'),-float('inf')):case('bad-cap-'+str(limit),'InvalidLimit',{'limit':limit})
 for limit in(2.,2.5,4.,16.):case('cap-'+str(limit),'Applied',{'limit':limit})
 case('zero-texture','NoTexture',{'binding':0})
 case('ES3-sampler','BoundSampler',{'sampler':7})
 case('ES2-no-sampler-query','Applied',{'version':b'OpenGL ES 2.0 test','sampler':7})
 for old in(0.,.999,-1.,float('nan'),float('inf')):case('bad-existing-'+str(old),'InvalidExisting',{'existing':old})
 for old in(4.,8.,16.):case('preserve-existing-'+str(old),'AlreadySufficient',{'existing':old})
 # Two independent fake contexts and repeated call: no cached ID/cap/extension.
 a=Fake();b=Fake(extensions=b'');assert apply(fn,a.api).reason==0 and apply(fn,b.api).reason==6 and apply(fn,a.api).reason==0;checks+=1
 report={'schema':'rrp-late-sampler-compiled-core-tests-v1','passed':True,'checks':checks,'caseCount':len(cases),'cases':cases,'extraContextSequenceTest':True,'sourceSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'DLL_SHA256':hashlib.sha256((ROOT/'sampler_test.dll').read_bytes()).hexdigest(),'boundary':'actual native Windows core DLL; GL/EGL callbacks deliberately synthetic, no driver claims'}
 (ROOT/'core-test-report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='cases'}))
if __name__=='__main__':main()
