import ctypes as C,json,datetime,pathlib,hashlib
from host_egl import Context,ROOT
from native_policy import Policy,sha,U,I,F,P,CORE
ctx=Context(16,16,3);policy=Policy(ctx);g={};checks=[];textures=[];samplers=[]
def fn(n,r,a):g[n]=ctx.fn(n,r,a);return g[n]
gen=fn('glGenTextures',None,[I,C.POINTER(U)]);bind=fn('glBindTexture',None,[U,U]);delete=fn('glDeleteTextures',None,[I,C.POINTER(U)]);image=fn('glTexImage2D',None,[U,I,I,I,I,I,U,U,P]);active=fn('glActiveTexture',None,[U]);err=fn('glGetError',U,[]);viewport=fn('glViewport',None,[I,I,I,I]);enable=fn('glEnable',None,[U]);uniform=fn('glUniform1f',None,[I,F]);use=fn('glUseProgram',None,[U]);gsam=fn('glGenSamplers',None,[I,C.POINTER(U)]);bsam=fn('glBindSampler',None,[U,U]);dsam=fn('glDeleteSamplers',None,[I,C.POINTER(U)]);sp=fn('glSamplerParameterf',None,[U,U,F]);getsp=fn('glGetSamplerParameterfv',None,[U,U,C.POINTER(F)])
def integer(n,count=1):a=(I*count)();policy.gi(n,a);return list(a)
def parameter(n):a=F();policy.gt(0xde1,n,C.byref(a));return a.value
def check(ok,label):assert ok,label;checks.append(label)
def errors():r=[]
def drain():
 out=[]
 for _ in range(8):
  e=err()
  if not e:return out
  out.append(e)
 raise AssertionError('unbounded GL error sequence')
def texture():
 t=U();gen(1,C.byref(t));textures.append(t);bind(0xde1,t.value)
 for level,size in enumerate([4,2,1]):
  data=(C.c_ubyte*(size*size*4))(*([64,96,128,127]*(size*size)));image(0xde1,level,0x1908,size,size,0,0x1908,0x1401,C.cast(data,P))
 policy.pi(0xde1,0x2801,0x2601);return t
failure=None
try:
 check('GL_EXT_texture_filter_anisotropic'in ctx.extensions.split(),'actual EXT capability');check(ctx.version.startswith('OpenGL ES 3'),'actual ES3 sampler-object tests');check(not drain(),'initial clean error queue')
 a=texture();policy.pi(0xde1,0x2802,0x8370);policy.pi(0xde1,0x2803,0x812f);viewport(2,3,7,9)
 snapshot={n:integer(n,4 if n==0xba2 else 1)for n in[0x84e0,0x8069,0x8919,0x8b8d,0x8ca6,0x8caa,0xba2]};wrap=[parameter(0x2802),parameter(0x2803),parameter(0x2800)]
 result=policy.run();check(result.reason==0 and parameter(0x84fe)==4,'compiled core invokes actual EXT4');check(snapshot=={n:integer(n,4 if n==0xba2 else 1)for n in snapshot},'active unit bindings program framebuffer viewport unchanged');check(wrap==[parameter(0x2802),parameter(0x2803),parameter(0x2800)],'wrap and MAG unchanged');check(not drain(),'valid activation adds no GL errors')
 for seed,expected in [(lambda:enable(0xdead),0x500),(lambda:policy.pi(0xde1,0x813d,-1),0x501),(lambda:(use(0),uniform(0,1.)),0x502)]:
  policy.pf(0xde1,0x84fe,1);drain();seed();result=policy.run();check(result.reason==0 and drain()==[expected],'pre-existing error retained '+hex(expected))
 for value in range(0x2700,0x2704):
  policy.pf(0xde1,0x84fe,1);result=policy.run(value=value);check(result.reason==0 and int(parameter(0x2801))==value and parameter(0x84fe)==4,'all four real mip modes preserved '+hex(value))
 policy.pf(0xde1,0x84fe,8);check(policy.run().reason==11 and parameter(0x84fe)==8 and not any(e[0]=='augment'for e in policy.events),'existing8 not reduced')
 policy.pf(0xde1,0x84fe,1);policy.run();policy.run(value=0x2601);check(parameter(0x84fe)==4 and policy.events==[('original',0xde1,0x2801,0x2601)],'documented persistence after later nonmip MIN')
 s=U();gsam(1,C.byref(s));samplers.append(s);sp(s.value,0x84fe,2);bsam(0,s.value);policy.pf(0xde1,0x84fe,1);result=policy.run();v=F();getsp(s.value,0x84fe,C.byref(v));check(result.reason==9 and parameter(0x84fe)==1 and v.value==2 and integer(0x8919)==[s.value],'bound sampler object and texture state preserved');bsam(0,0)
 active(0x84c3);b=texture();result=policy.run();check(result.reason==0 and parameter(0x84fe)==4 and integer(0x84e0)==[0x84c3],'currently active unit3 applied without switching');active(0x84c0);bind(0xde1,a.value);check(parameter(0x84fe)==1,'other texture unit unaffected')
 active(0x84c3);old=b.value;delete(1,C.byref(b));textures.remove(b);fresh=texture();check(parameter(0x84fe)==1,'new object starts with default anisotropy');check(policy.run().reason==0 and parameter(0x84fe)==4,'deleted/new object never skipped by cached ID')
 bind(0xde1,0);drain();policy.pi(0xde1,0x2801,0x2703);baselineZero=drain();result=policy.run();zeroErrors=drain();check(result.reason==8 and zeroErrors==baselineZero and not any(e[0]=='augment'for e in policy.events),'default texture0 never augmented and original errors preserved');bind(0xde1,fresh.value)
 for args in [(0xdead,0x2801,0x2703),(0xde1,0x2801,0xdead)]:
  drain();policy.run(*args);check(policy.events==[('original',*args)]and drain()==[0x500],'invalid enum preserved through original only')
 # Resize only the owned EGL pbuffer, retaining the current context and texture.
 query=ctx.egl.eglQuerySurface;query.restype=U;query.argtypes=[P,P,I,C.POINTER(I)];configId=I();check(query(ctx.d,ctx.surface,0x3028,C.byref(configId))==1,'query exact compatible EGL config');before=parameter(0x84fe);check(ctx.make(ctx.d,None,None,None)==1,'release current before resize');check(ctx.destroySurface(ctx.d,ctx.surface)==1,'destroy old pbuffer');cfg=C.c_void_p();count=I();attrs=(I*3)(0x3028,configId.value,0x3038);check(ctx.choose(ctx.d,attrs,C.byref(cfg),1,C.byref(count))==1 and count.value==1,'choose replacement pbuffer config');surfaceAttrs=(I*5)(0x3057,32,0x3056,24,0x3038);ctx.surface=ctx.surfaceFn(ctx.d,cfg,surfaceAttrs);check(bool(ctx.surface)and ctx.make(ctx.d,ctx.surface,ctx.surface,ctx.context)==1,'resized pbuffer current');check(parameter(0x84fe)==before and policy.run().reason==11,'resize does not lose texture state or create cache state')
 check(ctx.make(ctx.d,None,None,None)==1,'release context for no-context path');policy.forwardOriginal=False;result=policy.run();check(result.reason==4 and policy.events==[('original',0xde1,0x2801,0x2703),('context',)],'actual EGL no-context has no extra GL queries');policy.forwardOriginal=True;check(ctx.make(ctx.d,ctx.surface,ctx.surface,ctx.context)==1,'restore owned context');check(not drain(),'final GL errors clean')
except BaseException as e:failure=repr(e)
finally:
 ctx.make(ctx.d,ctx.surface,ctx.surface,ctx.context)
 for s in samplers:dsam(1,C.byref(s))
 for t in textures:delete(1,C.byref(t))
 ctx.close()
policy.unchanged();report={'schema':'rrp-late-independent-realGL-state-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':len(checks),'checksCompleted':checks,'failure':failure,'actualGLVersion':ctx.version,'renderer':ctx.renderer,'DLL_SHA256':sha(CORE/'sampler_test.dll'),'coreSourcePins':policy.pins,'sourceSHA256':sha(pathlib.Path(__file__)),'helperSHA256':sha(ROOT/'host_egl.py'),'nativeFFISHA256':sha(ROOT/'native_policy.py'),'limits':['Actual host Intel ANGLE GLES3 only; no actual ES2 driver qualification, Game/Android/physicalphone/FPS claim.','No-context forwarding uses a spy original callback to avoid invoking undefined no-context driver behavior; actual EGL context query and no-extra-query branch are exercised.','Native caller/foreign-caller authentication is outside pure core and must be qualified on final integration separately.'],'AVDStarted':False,'GameStarted':False};out=ROOT/'state-verification.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':len(checks),'failure':failure}));raise SystemExit(0 if failure is None else 1)
