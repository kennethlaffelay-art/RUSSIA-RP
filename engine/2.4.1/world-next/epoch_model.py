"""Finite metadata model, NOT a Game hook/runtime implementation.

Each transition is an abstract linearization event. This does not implement a
mutex, prove native memory lifetime or authorize real GL work. Delivery always
fails closed without an independently proven caller serialization lease.
"""
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent

@dataclass(frozen=True)
class Token:
 epoch:int
 queue:int
 session:int
 ticket:int=0

@dataclass(frozen=True)
class Selection:
 token:Token
 payload:int

@dataclass(frozen=True)
class CallerLease:
 # An abstract hypothesis for model exploration only. The current native
 # research does NOT supply this proof; a boolean is not a production lease.
 independently_proven:bool=False
 scope:str=''
 epoch:int=0

class Model:
 Capacity=2  # Exhaustive small model; a future bounded native registry may128.
 def __init__(self):
  self.epoch=1;self.phase='dormant';self.queue=0;self.session=0;self.ticket=0
  self.tags={};self.completed=0;self.last=0;self.scopes={};self.next_scope=0
 def retire(self,phase):
  self.epoch+=1;self.phase=phase;self.tags.clear();self.completed=self.last=0
 def init_begin(self):
  self.scopes.clear();self.retire('initializing');return self.epoch
 def init_end(self,stamp,queue,session):
  if stamp!=self.epoch or self.phase!='initializing':return False
  self.queue=queue;self.session=session;self.phase='dormant';return True
 def flush_begin(self):
  if self.phase in('dead','initializing')or not self.queue:return None
  self.retire('flushing');self.next_scope+=1;scope=self.next_scope
  self.scopes[scope]=(self.queue,self.session);return scope
 def flush_end(self,scope):
  if scope not in self.scopes:return False
  pair=self.scopes.pop(scope)
  if pair!=(self.queue,self.session)or self.phase=='dead':return False
  if not self.scopes:self.retire('open')
  return True
 def kill(self):
  self.scopes.clear();self.retire('dead')
 def reserve(self):
  if self.phase!='open':return None
  self.ticket+=1;return Token(self.epoch,self.queue,self.session,self.ticket)
 def current(self,token):
  return token is not None and self.phase=='open'and(token.epoch,token.queue,token.session)==(self.epoch,self.queue,self.session)
 def publish(self,token,payload,exact_native_owner=False):
  # exact_native_owner is an explicit unproven provider precondition. An
  # after-write snapshot is NOT proof that this is the caller's own packet.
  if not exact_native_owner or not self.current(token):return False
  if payload<=self.completed:return False
  if payload<=self.last or payload in self.tags or len(self.tags)>=self.Capacity:
   self.retire('dormant');return False
  self.tags[payload]=token;self.last=payload;return True
 def consumer_begin(self):
  return Token(self.epoch,self.queue,self.session)if self.phase=='open'else None
 def complete(self,before,payload):
  if not self.current(before):return None
  if payload<self.completed:self.retire('dormant');return None
  self.completed=payload;token=self.tags.pop(payload,None)
  self.tags={p:t for p,t in self.tags.items()if p>payload}
  if token is None:return None
  assert self.current(token)and token.epoch==before.epoch
  return Selection(token,payload)
 def authorize(self,ready,lease=None):
  # This is a gate, not a TOCTOU cure. A genuine lease must additionally prove
  # physical native worker/frame/session lifetime through callback completion,
  # without holding this registry lock through native or GL calls or waiting.
  return bool(ready and self.current(ready.token)and lease and lease.independently_proven and lease.epoch==ready.token.epoch and lease.scope=='native-consumer-through-callback-physical-frame-lifetime')

def open_model():
 m=Model();stamp=m.init_begin();assert m.init_end(stamp,0x2000000,41)
 assert m.reserve()is None
 scope=m.flush_begin();assert m.flush_end(scope)and m.phase=='open';return m

def main():
 checks=[];negative=[]
 def check(name,condition):
  if not condition:raise AssertionError(name)
  checks.append(name)
 m=open_model();a=m.reserve();check('ordinary-publish',m.publish(a,4,True));c=m.consumer_begin();ready=m.complete(c,4)
 check('ordinary-selection-metadata',ready and ready.token==a)
 check('no-lease-default-is-fail-closed',not m.authorize(ready))
 m=open_model();old=m.reserve();scope=m.flush_begin();m.flush_end(scope)
 check('late-producer-rejects-pre-flush-epoch',not m.publish(old,4,True))
 negative.append({'schedule':'reserveA(G1) -> native existingFlush begins -> worker rewinds -> existingFlush returns(G2) -> late publishA at reused address','newModel':'rejects token G1','legacyRisk':'post-only publication could stamp a current-generation tag without carrying its pre-native epoch','liveScheduleProven':False})
 m=open_model();a=m.reserve();m.publish(a,4,True);oldc=m.consumer_begin();scope=m.flush_begin();m.flush_end(scope);b=m.reserve();m.publish(b,4,True)
 check('old-consumer-completion-rejects-new-generation',m.complete(oldc,4)is None and m.tags.get(4)==b)
 check('new-consumer-can-select-new-tag',m.complete(m.consumer_begin(),4).token==b)
 m=open_model();a=m.flush_begin();b=m.flush_begin();m.flush_end(a)
 check('nested-native-flush-remains-closed',m.phase=='flushing'and m.reserve()is None);m.flush_end(b);check('last-real-native-return-opens-fresh-epoch',m.phase=='open')
 m=open_model();scope=m.flush_begin();m.kill();check('late-flush-return-cannot-reopen-after-Kill',not m.flush_end(scope)and m.phase=='dead')
 m=Model();stamp=m.init_begin();m.kill();check('late-Initialize-return-cannot-reopen',not m.init_end(stamp,0x2000000,41))
 m=open_model();a=m.reserve();m.publish(a,20,True);check('unobserved-address-regression-retires',not m.publish(m.reserve(),4,True)and m.phase=='dormant')
 m=open_model();m.publish(m.reserve(),4,True);m.publish(m.reserve(),20,True);check('fixed-capacity-exhaustion-retires',not m.publish(m.reserve(),36,True)and m.phase=='dormant')
 m=open_model();m.complete(m.consumer_begin(),4);check('same-epoch-completed-watermark-rejects-late-tag',not m.publish(m.reserve(),4,True))
 # The important unresolved negative: a successful recheck is not a lease.
 m=open_model();m.publish(m.reserve(),4,True);ready=m.complete(m.consumer_begin(),4);guard_before=m.current(ready.token);oldsession=m.session
 m.flush_begin();check('retire-after-selection-same-session',guard_before and m.session==oldsession and not m.current(ready.token))
 check('post-unlock-callback-fails-closed-without-lease',not m.authorize(ready))
 negative.append({'schedule':'select ready under registry lock -> unlock -> epoch recheck returns true -> native/control retirement at same renderer session -> callback','sameRendererSession':True,'whySecondRecheckIsInsufficient':'Retirement can occur after any finite unlocked recheck. Holding registry mutex across GL or adding waits is forbidden.','requiredProof':'Caller-owned native consumer serialization and physical frame/context lifetime through callback return.','actualNativeLeaseProven':False,'defaultWithoutLease':'skip callback'})
 # Safety is not availability. The normal native Flush drain loses an already
 # published world tag in this deliberately conservative single-epoch model.
 m=open_model();world=m.reserve();m.publish(world,4,True);scope=m.flush_begin()
 drained=m.complete(m.consumer_begin(),4);m.flush_end(scope)
 check('normal-Flush-drain-is-safe-but-world-copy-is-lost',drained is None and m.phase=='open')
 negative.append({'schedule':'producerReserve -> publishWorld -> existingNativeFlushBegin -> workerConsumer -> existingNativeFlushEnd','singleEpochModelSelection':None,'availabilityFinding':'beforeFlush retires/clears the tag before its normal worker drain. This safe model may suppress most or all useful world passes depending on scheduling.','functionalWorldPassProven':False,'futureDirectionOnly':'Separate drainingEpoch for already queued consumers from a closed/new producerEpoch, only after proving exact native rewind boundary plus worker physical-frame serialization lease. Do not enable without that proof.'})
 # Explore all event orders satisfying only the known local before/after
 # dependencies. The model conservatively closes on unobserved pointer reuse.
 names=('pubA','consumerBegin','consumerEnd','flushBegin','flushEnd','reserveB','pubB');schedules=0;selections=0
 for order in permutations(names):
  pos={n:i for i,n in enumerate(order)}
  if not(pos['consumerBegin']<pos['consumerEnd']and pos['flushBegin']<pos['flushEnd']and pos['reserveB']<pos['pubB']):continue
  m=open_model();a=m.reserve();b=c=scope=None
  for event in order:
   if event=='pubA':m.publish(a,4,True)
   elif event=='consumerBegin':c=m.consumer_begin()
   elif event=='consumerEnd':
    ready=m.complete(c,4)
    if ready:
     selections+=1;assert m.current(ready.token)and ready.token.epoch==c.epoch
     assert not m.authorize(ready)
   elif event=='flushBegin':scope=m.flush_begin()
   elif event=='flushEnd':m.flush_end(scope)
   elif event=='reserveB':b=m.reserve()
   elif event=='pubB':m.publish(b,4,True)
   assert len(m.tags)<=m.Capacity
  schedules+=1
 check('all-explored-orders-preserve-metadata-epoch',schedules==630)
 out={'schema':'rrp-world-next-epoch-metadata-model-v1','passed':True,'checks':len(checks),'checkNames':checks,'eventSchedules':schedules,'metadataSelections':selections,'defaultGPUAuthorizations':0,'actualNativeDeliveryLeaseProven':False,'functionalWorldPassProven':False,'normalFlushDrainAvailabilityProven':False,'actualGameHooksInstalled':0,'productionBridgeEnabled':False,'negativeSchedules':negative,'scope':'Abstract serialized registry events with exact native packet ownership supplied as a precondition. No actual mutex/native producer/consumer/GL execution. Safety invariants passing does not establish a functional render pass.','remainingProofs':['All native queue rewind/lifetime entry paths observed before mutation.','Correct original ABI and exact caller/payload ownership.','Real native serialization/physical world-frame lifetime through unlocked renderer callback; no epoch recheck substitutes for this.','Availability during normal native Flush drain; conservative single-epoch retirement intentionally loses that world tag.','Bounded try-lock implementation must fail closed on contention rather than add waits.'],'sourceSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 (R/'epoch-model-report.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps({k:out[k]for k in('passed','checks','eventSchedules','metadataSelections','defaultGPUAuthorizations')}))
if __name__=='__main__':main()
