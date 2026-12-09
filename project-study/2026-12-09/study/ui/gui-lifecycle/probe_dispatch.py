"""Finite interpreter for actual selected DEX dispatcher bodies; all UI/JNI stubbed.

This verifies capture/dispatch/forcedHidden branches, not real Android scheduling,
factory constructors, View state, native communication or lifecycle safety.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
def signed(v,b):return v-(1<<b)if v&(1<<(b-1))else v
def key(m):return(m['class'],m['name'],m['prototype'])
GUI='Lcom/wn/blackrussia/game/GUIManager;';NATIVE='Lcom/wn/blackrussia/game/ui/NativeGui;';SYN=GUI[:-1]+'$$ExternalSyntheticLambda0;'
data=json.loads((OUT/'current-lifecycle-bytecode.json').read_text('utf8'))
methods={key(m['method']):m for n,c in data['classes'].items()for m in c['methods']}
registry=json.loads((OUT.parent/'gui-registry-provenance.json').read_text('utf8'))['inheritedRegistry']
EXECUTED={}
class World:
 def __init__(self,on_ui=True,base_destroy=False,always_post=False):
  self.on_ui=on_ui;self.base_destroy=base_destroy;self.always_post=always_post;self.events=[];self.queue=[];self.steps=0
  self.instances={};self.hidden=set();self.manager={'class':GUI,'fields':{}};self.activity={'class':'fixture/Activity','fields':{}}
  self.fields={'INSTANCE':self.manager,'instances':self.instances,'forcedHidden':self.hidden,'constructingId':-999,
               'Companion':{'class':NATIVE[:-1]+'$Companion;','fields':{}},'hiddenHud':0,'hiddenChat':0,
               'list':{r['id']:{'class':'fixture/Class','uiId':r['id']}for r in registry}}
 def call(self,m,args):
  cls,name,proto=key(m)
  if cls=='Lkotlin/jvm/internal/Intrinsics;':
   assert args[0]is not None,'null input';return None
  if cls=='Lcom/wn/blackrussia/game/Multiplayer;'and name=='getInstance':return self.activity
  if name=='runOnUiThread':
   inline=self.on_ui and not self.always_post
   self.events.append(['runOnUiThread','inline'if inline else'queued'])
   if inline:self.run((args[1]['class'],'run','()V'),[args[1]])
   else:self.queue.append(args[1])
   return None
  if cls=='Ljava/lang/Integer;'and name=='valueOf':return args[0]
  if cls in('Ljava/util/HashMap;','Ljava/util/Map;'):
   if name=='get':return args[0].get(args[1])
   if name=='put':
    old=args[0].get(args[1]);args[0][args[1]]=args[2];return old
   if name=='containsKey':return args[1]in args[0]
   if name=='remove':return args[0].pop(args[1],None)
  if cls=='Ljava/util/Collection;':
   if name=='add':args[0].add(args[1]);return True
   if name=='remove':
    exists=args[1]in args[0];args[0].discard(args[1]);return exists
  if cls=='Lkotlin/jvm/JvmClassMappingKt;'and name=='getJavaClass':return args[0]
  if cls=='Ljava/lang/Class;'and name=='newInstance':
   own=self.fields['constructingId'];self.events.append(['factoryConstructorStub',args[0]['uiId'],own])
   return self.fake_native(own)
  if cls=='Lkotlin/Lazy;'and name=='getValue':return args[0]['value']
  if cls=='Landroid/view/View;'and name=='getParent':return args[0].get('parent')
  if cls=='Landroid/view/ViewGroup;'and name=='removeView':args[1]['parent']=None;return None
  if cls==NATIVE[:-1]+'$Companion;':
   if name=='nativeSendPacket':self.events.append(['nativePacketStub',*args[1:]]);return None
   if name=='applyInterfaceState':self.events.append(['applyInterfaceStateStub']);return None
  if cls==NATIVE:
   if self.base_destroy and(name in('destroy','destroy$lambda$1','sendPacket','getUiId','getViewToAdd')or name.startswith('$r8$lambda$')):
    if name=='destroy':self.events.append(['destroy',args[0]['uiId']])
    return self.run(key(m),args)
   self.events.append([name,args[0]['uiId'],*args[1:]]);return None
  if cls=='Ljava/lang/Object;'and name=='<init>':return None
  assert cls==GUI or cls==SYN or cls.startswith(NATIVE[:-1]+'$'),('Unstubbed invocation',m)
  return self.run(key(m),args)
 def fake_native(self,own):
  parent={'class':'fixture/ViewGroup'};view={'class':'fixture/View','parent':parent}
  # HUD identity0 makes both permission flags true in the real constructor table.
  return {'class':NATIVE,'uiId':own,'fields':{'destroyed':False,'hud':True,'chat':True,'ownUiId':own,
          'viewToAdd$delegate':{'class':'fixture/Lazy','value':view},'rootView':parent}}
 def run(self,method,args):
  m=methods[method];head=m['header'];regs=[None]*head['registers'];regs[-head['incoming']:]=args
  EXECUTED[method]=m['codeWordsSHA256']
  code={i['word']:i for i in m['instructions']};pc=0;last=None
  while pc in code:
   self.steps+=1;assert self.steps<3000,'finite instruction budget'
   i=code[pc];w=i['words'];op=int(i['opcode'],16);nxt=pc+len(w)
   if op==0x0e:return None
   if op in(0x0f,0x10,0x11):return regs[w[0]>>8]
   if op in(1,4,7):regs[(w[0]>>8)&15]=regs[w[0]>>12]
   elif op in(2,5,8):regs[w[0]>>8]=regs[w[1]]
   elif op in(0x0a,0x0b,0x0c):regs[w[0]>>8]=last
   elif op==0x12:regs[(w[0]>>8)&15]=signed(w[0]>>12,4)
   elif op==0x13:regs[w[0]>>8]=signed(w[1],16)
   elif op==0x14:regs[w[0]>>8]=signed(w[1]|w[2]<<16,32)
   elif op in(0x1a,0x1b):regs[w[0]>>8]=i['string']
   elif op==0x22:regs[w[0]>>8]={'class':i['type'],'fields':{}}
   elif op==0x20:
    value=regs[w[0]>>12];regs[(w[0]>>8)&15]=isinstance(value,dict)and value.get('class')=='fixture/ViewGroup'
   elif op==0x1f:pass
   elif op in(0x60,0x62):regs[w[0]>>8]=self.fields[i['field']['name']]
   elif op in(0x67,0x69):self.fields[i['field']['name']]=regs[w[0]>>8]
   elif op in(0x52,0x54,0x55):regs[(w[0]>>8)&15]=regs[w[0]>>12]['fields'][i['field']['name']]
   elif op in(0x59,0x5b,0x5c):regs[w[0]>>12]['fields'][i['field']['name']]=regs[(w[0]>>8)&15]
   elif 'invoke'in i:last=self.call(i['invoke'],[regs[r]for r in i['argumentRegisters']])
   elif op in(0x32,0x33):
    aa,bb=regs[(w[0]>>8)&15],regs[w[0]>>12];eq=(aa==bb)if isinstance(aa,(str,int,bool,type(None)))else aa is bb
    if eq==(op==0x32):nxt=pc+signed(w[1],16)
   elif op in(0x38,0x39):
    value=regs[w[0]>>8];zero=value is None or value is False or(isinstance(value,int)and value==0)
    if zero==(op==0x38):nxt=pc+signed(w[1],16)
   elif op in(0x3a,0x3b):
    value=regs[w[0]>>8]
    if (value<0)==(op==0x3a):nxt=pc+signed(w[1],16)
   elif op==0x28:nxt=pc+signed(w[0]>>8,8)
   elif op==0x29:nxt=pc+signed(w[1],16)
   else:raise AssertionError(('Unsupported opcode',method,pc,hex(op)))
   pc=nxt
  raise AssertionError(('Method fell off end',method,pc))
 def packet(self,ui,action,text='{}'):
  self.run((GUI,'receiveUiPacket','(IILjava/lang/String;)V'),[ui,action,text])
 def drain(self):
  self.on_ui=True
  while self.queue:
   runnable=self.queue.pop(0);self.run((runnable['class'],'run','()V'),[runnable])
def main():
 results=[]
 for ui,action,expected in [(22,-4,'toggle'),(22,-3,'toggle'),(22,-1,'reopen'),(22,-6,'bringToTop'),(22,0,'receivePacket'),(22,-5,'receivePacket'),(35,0,None),(35,-4,None),(999,-2,None)]:
  for inline in(True,False):
   world=World(inline);world.packet(ui,action,'{"fixture":1}')
   if not inline:
    assert not world.instances and not world.hidden
    world.drain()
   native=[e for e in world.events if e[0]in('toggle','reopen','bringToTop','receivePacket','destroy')]
   assert [e[0]for e in native]==([expected]if expected else[])
   if action==-4:assert ui in world.hidden
   if action in(-3,-1):assert ui not in world.hidden
   if action==-2:assert not any(e[0]=='factoryConstructorStub'for e in world.events)
   assert world.fields['constructingId']==-999
   if native and expected=='receivePacket':assert native[0][2:]==[action,'{"fixture":1}']
   results.append({'UIID':ui,'action':action,'initialCallingThread':'UI'if inline else'worker','events':world.events,'forcedHidden':sorted(world.hidden),'instructions':world.steps,'passed':True})
 world=World();world.instances[22]={'class':NATIVE,'uiId':22,'fields':{}};world.packet(22,-2)
 assert [e[0]for e in world.events]==['runOnUiThread','destroy']
 results.append({'case':'destroy existing without constructing another','events':world.events,'instructions':world.steps,'passed':True})
 world=World();world.packet(22,-4);world.packet(22,-6);assert22=22 in world.hidden;assert assert22
 world.packet(22,-3);assert22=22 in world.hidden;assert not assert22
 results.append({'case':'hide-gotop-show preserves then clears forcedHidden','events':world.events,'passed':True})
 for always_post in(False,True):
  world=World(False,base_destroy=True,always_post=always_post);old=world.fake_native(0);world.instances[0]=old
  world.packet(0,-2);world.packet(0,-1);world.drain()
  expected_present=not always_post
  assert(0 in world.instances)==expected_present
  if expected_present:assert world.instances[0]is not old
  assert len([e for e in world.events if e[0]=='nativePacketStub'])==1
  results.append({'case':'destroy then create, '+('hypothetical always-post scheduler'if always_post else'Android inline-on-UI specification'),
                  'events':world.events,'finalInstancePresent':0 in world.instances,'expectedPresent':expected_present,'instructions':world.steps,
                  'scope':'Actual dispatcher + base destroy/send/delete bytecode; constructors/View/Companion/JNI stubbed. Hypothetical scheduler differs from current Android.', 'passed':True})
 world=World(False,base_destroy=True);old=world.fake_native(0);world.instances[0]=old
 method=methods[(NATIVE,'destroy','()V')]['method'];world.call(method,[old]);world.call(method,[old]);world.drain()
 assert len([e for e in world.events if e[0]=='nativePacketStub'])==1
 assert old['fields']['destroyed']and 0 not in world.instances
 results.append({'case':'two queued base destroys send one close packet','events':world.events,'instructions':world.steps,'passed':True})
 report={'schema':'rrp-current-gui-dispatch-finite-interpreter-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'fixtures':len(results),
         'actualAndroidGameExecuted':False,'UIShown':False,'factoryConstructorsExecuted':False,'JNIInvoked':False,
         'executedOriginalMethods':'GUIManager receiveUiPacket, captured Runnable constructor/run, forwarding lambda, getInstance, deleteIfExists.',
         'AndroidRunOnUiThread':'specification stub: UI inline, worker queued; not a measured platform test.',
         'receiverBehavior':'First20 cases record NativeGui calls only. Extra3 execute base destroy/send/getUiId/getViewToAdd and actual captured destroy Runnable; Views/Companion/JNI stubbed, flags seeded from HUD0 constructor contract.',
         'inputSHA256':hashlib.sha256((OUT/'current-lifecycle-bytecode.json').read_bytes()).hexdigest(),
         'executedMethodCodePins':[{'class':k[0],'method':k[1],'prototype':k[2],'codeWordsSHA256':v}for k,v in sorted(EXECUTED.items())],
         'rawDEXSource':'current-lifecycle-bytecode.json with SHA pins in HANDOFF/contract','cases':results,'passed':True}
 (OUT/'dispatch-fixtures.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'fixtures':len(results),'passed':True,'maxInstructions':max(r.get('instructions',0)for r in results)}))
if __name__=='__main__':main()
