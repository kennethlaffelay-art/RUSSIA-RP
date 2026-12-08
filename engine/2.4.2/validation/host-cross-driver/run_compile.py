"""Bounded real Intel ANGLE compile/link/metadata only. No pixels, AVD or Game."""
import pathlib,sys,json,ctypes as C,hashlib,datetime,shutil,argparse
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;W=V.parents[2];P=E/'research/host-cross-driver';PRE=E/'research/host-preview';sys.path.insert(0,str(PRE));from probe_egl import Context
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def bind(p):return {'path':str(p.relative_to(W)).replace('\\','/'),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=pathlib.Path,required=True);a=ap.parse_args();manifest=a.manifest.resolve();assert manifest.is_relative_to(P.resolve());m=read(manifest);rows=m.get('profiles',m.get('pairs'));assert isinstance(rows,list)and len(rows)==56
 build=read(P/'build-report.json');pins=build['sourceSHA256'];assert all(sha(W/p)==d for p,d in pins.items());assert sha(P/'shader-probe.so')==build['probeSHA256'];manifestSha=sha(manifest)
 ctx=Context(16,16,3);U=C.c_uint;I=C.c_int;CP=C.c_char_p;PI=C.POINTER(I);g={}
 defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(CP),PI]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,PI]),'glGetShaderInfoLog':(None,[U,I,PI,CP]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,CP]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,PI]),'glGetProgramInfoLog':(None,[U,I,PI,CP]),'glGetActiveUniform':(None,[U,U,I,PI,PI,C.POINTER(U),CP]),'glGetActiveAttrib':(None,[U,U,I,PI,PI,C.POINTER(U),CP]),'glGetAttribLocation':(I,[U,CP]),'glGetUniformLocation':(I,[U,CP]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glGetError':(U,[]),'glGetIntegerv':(None,[U,PI])}
 for name,(result,args)in defs.items():g[name]=ctx.fn(name,result,args)
 def metadata(program,uniforms):
  count=I();g['glGetProgramiv'](program,0x8b86 if uniforms else 0x8b89,C.byref(count));assert 0<=count.value<=256;found=[]
  for index in range(count.value):
   n=I();size=I();kind=U();buf=C.create_string_buffer(1024);g['glGetActiveUniform'if uniforms else'glGetActiveAttrib'](program,index,len(buf),C.byref(n),C.byref(size),C.byref(kind),buf);assert 0<n.value<len(buf);found.append({'name':buf.value.decode(),'type':kind.value,'size':size.value})
  return sorted(found,key=lambda r:r['name'])
 def stage(row,key):
  r=row['stages'][key];p=(P/r['file']).resolve();assert p.is_relative_to(P.resolve())and p.stat().st_size<=65536;data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==r['sha256']and len(data)==r['bytes'];return data
 results=[];failure=None;caps={};started=datetime.datetime.now(datetime.timezone.utc).isoformat()
 try:
  for name,token in [('varyingVectors',0x8dfc),('vertexUniformVectors',0x8dfb),('fragmentUniformVectors',0x8dfd)]:v=I();g['glGetIntegerv'](token,C.byref(v));caps[name]=v.value
  assert g['glGetError']()==0 and ctx.version.startswith('OpenGL ES 3')and 'Intel'in ctx.renderer
  names=set()
  for row in rows:
   name=row.get('name',row.get('profile'));assert isinstance(name,str)and name not in names;names.add(name);programs=[];shaders=[];info={}
   try:
    for variant in ['before','after']:
     ids=[]
     for suffix,kind in [('vertex',0x8b31),('fragment',0x8b30)]:
      data=stage(row,variant+'.'+suffix);sid=g['glCreateShader'](kind);shaders.append(sid);pointer=CP(data);n=I(len(data));g['glShaderSource'](sid,1,C.byref(pointer),C.byref(n));g['glCompileShader'](sid);status=I();g['glGetShaderiv'](sid,0x8b81,C.byref(status));log=C.create_string_buffer(8192);g['glGetShaderInfoLog'](sid,len(log),None,log);assert status.value==1,(name,variant,suffix,log.value.decode());ids.append(sid)
     program=g['glCreateProgram']();programs.append(program)
     for sid in ids:g['glAttachShader'](program,sid)
     for index,attribute in enumerate(['Position','Normal','GlobalColor','TexCoord0','BoneWeight','BoneIndices']):g['glBindAttribLocation'](program,index,attribute.encode())
     g['glLinkProgram'](program);status=I();g['glGetProgramiv'](program,0x8b82,C.byref(status));log=C.create_string_buffer(8192);g['glGetProgramInfoLog'](program,len(log),None,log);assert status.value==1,(name,variant,'link',log.value.decode());info[variant]={'uniforms':metadata(program,True),'attributes':metadata(program,False),'linked':True}
     for index,attribute in enumerate(['Position','Normal','GlobalColor','TexCoord0','BoneWeight','BoneIndices']):location=g['glGetAttribLocation'](program,attribute.encode());assert location in(-1,index),(name,attribute,location)
     assert g['glGetUniformLocation'](program,b'Bones[0]')>=0 and g['glGetUniformLocation'](program,b'DirLight2Direction')>=0
    assert info['before']['uniforms']==info['after']['uniforms']and info['before']['attributes']==info['after']['attributes'],('metadata',name);assert any(x['name']=='Bones[0]'and x['size']==96 for x in info['after']['uniforms']);assert g['glGetError']()==0;results.append({'profile':name,'uniformAttributeMetadataExact':True,'explicitBindingsPreserved':True,'boneArray96':True,'programs':info})
   finally:
    for program in programs:g['glDeleteProgram'](program)
    for shader in shaders:g['glDeleteShader'](shader)
  assert len(results)==56 and g['glGetError']()==0
 except BaseException as e:failure=repr(e)
 finally:ctx.close()
 assert sha(manifest)==manifestSha and all(sha(W/p)==d for p,d in pins.items());assert shutil.disk_usage(H).free>=800*1024**2
 source={**pins,str(pathlib.Path(__file__).relative_to(W)).replace('\\','/'):sha(pathlib.Path(__file__)),str((PRE/'probe_egl.py').relative_to(W)).replace('\\','/'):sha(PRE/'probe_egl.py')}
 report={'schema':'rrp-evening-intel56-compile-independent-v1','status':'passed'if failure is None else'failed','startedUTC':started,'completedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actualGLVersion':ctx.version,'renderer':ctx.renderer,'vendor':ctx.vendor,'caps':caps,'profilesPassed':len(results),'expectedProfiles':56,'programsLinked':len(results)*2,'shadersCompiled':len(results)*4,'failure':failure,'scope':'Actual Intel ANGLE host GLES3 compile/link of56 original and242+normal shader pairs, active metadata/array and explicit binding comparison.','sourceBinding':source,'artifactBinding':{'manifest':bind(manifest),'probeBuild':bind(P/'build-report.json'),'probeELF':bind(P/'shader-probe.so')},'profiles':results,'limits':['Compile/link and metadata only; no pixel/light oracle rerun,Game/OS startup,Android/ARM GPU,physicalphone,performance or animation claim.','Exact C++ stages are supplied by separately source-pinned bounded ARM64 Unicorn extraction; this host runner does not execute C++/VM or shipped GL hook wrapper.','Uses own tiny pbuffer on existing Windows ANGLE; no AVD/network/new drivers or released artifact mutations.'],'AVDStarted':False,'GameStarted':False,'physicalARMGameVerified':False}
 out=H/'independent-compile-report.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'profilesPassed':len(results),'report':str(out),'sha256':sha(out),'failure':failure}));return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
