import ctypes as C,json,threading,datetime,pathlib
from host_egl import Context,ROOT
from native_policy import Policy,sha,U,I,P,CORE
ctx=Context(16,16,3);policy=Policy(ctx);gen=ctx.fn('glGenTextures',None,[I,C.POINTER(U)]);bind=ctx.fn('glBindTexture',None,[U,U]);name=U();gen(1,C.byref(name));bind(0xde1,name.value);assert policy.run().reason==0
policy.forwardOriginal=False;threadResult=[]
def worker():
 result=policy.run();threadResult.append(result.reason);assert policy.events==[('original',0xde1,0x2801,0x2703),('context',)]
t=threading.Thread(target=worker);t.start();t.join();assert threadResult==[4]
ctx.close();result=policy.run();assert result.reason==4 and policy.events==[('original',0xde1,0x2801,0x2703),('context',)];policy.unchanged()
report={'status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':3,'checksCompleted':['Owned current context actualEXT activation','Other native thread without currentEGLContext never queries GL or sets anisotropy','After actual EGL context/surface destruction and termination never queries GL or sets anisotropy'],'DLL_SHA256':sha(CORE/'sampler_test.dll'),'sourceSHA256':sha(pathlib.Path(__file__)),'limits':['No-context original callback is a spy, avoiding undefined direct driver calls without context.','This proves context/thread liveness gating only; native caller authentication remains a separate integration requirement.'],'AVDStarted':False,'GameStarted':False};out=ROOT/'liveness-verification.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
