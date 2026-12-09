// Freestanding actual compiled component tests. No Game/JNI/GL/heap/CRT.
#include "qualified_sources.h"
using namespace rrp::night;using namespace rrp::night::lights;
#if defined(_WIN32)
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C" __attribute__((visibility("default")))
#endif
extern "C" void*memset(void*p,int value,usize size){auto*b=static_cast<u8*>(p);for(usize i=0;i<size;i++)b[i]=u8(value);return p;}
extern "C" void*memcpy(void*out,const void*input,usize size){auto*a=static_cast<u8*>(out);const auto*b=static_cast<const u8*>(input);for(usize i=0;i<size;i++)a[i]=b[i];return out;}
#if defined(_WIN32)
extern "C" int _fltused=0;
#endif
void*operator new(usize,void*p)noexcept{return p;}
struct Event{u32 kind{},program{};u64 generation{},epoch{},draw{};u8 mask{},spots{};bool lost{};};
static bool reenterConsumer()noexcept;
struct FakeSink{
 u64 builds{},retires{},uploads{},originals{},badSnapshots{},eventCount{};u32 nextProgram{100},mode{};
 bool attemptReentry{};u64 reentrantAttempts{},reentrantPumpAccepted{};
 Array<Event,2048>events{};Snapshot last{};
 void event(Event e)noexcept{events[eventCount%events.size()]=e;++eventCount;}
 static LinkProof build(void*user,const Ticket&t,const SourcePolicy&source)noexcept{
  auto&s=*static_cast<FakeSink*>(user);++s.builds;LinkProof result{s.nextProgram++,t.epoch,source.candidate,true,true};
  if(s.mode==1)result.linked=false;if(s.mode==2)result.actualCandidate.fragment.bytes[0]^=1;
  if(s.mode==3)++result.epoch;if(s.mode==4)result.exclusive=false;if(s.mode==5)result.program=0;if(s.mode==6)result.program=100;
  s.event({1,result.program,t.generation,t.epoch,0,0,0,false});return result;
 }
 static void retire(void*user,const ProgramBinding&b,bool lost)noexcept{auto&s=*static_cast<FakeSink*>(user);++s.retires;s.event({2,b.program,b.ticket.generation,b.ticket.epoch,0,0,0,lost});}
 static void owned(void*user,const ProgramBinding&b,u64 id,const Snapshot&snapshot,const UniformPacket&uniforms)noexcept{
  auto&s=*static_cast<FakeSink*>(user);++s.uploads;s.last=snapshot;
  if(s.attemptReentry){++s.reentrantAttempts;if(reenterConsumer())++s.reentrantPumpAccepted;}
  bool good=finite(snapshot.roleTag)&&finite(snapshot.materialDiffuse)&&!(snapshot.dynamicMask&~snapshot.validMask)&&!(snapshot.spotMask&~snapshot.dynamicMask);
  if(!snapshot.dynamicMask){Snapshot zero{};const auto*a=reinterpret_cast<const u8*>(&snapshot),*z=reinterpret_cast<const u8*>(&zero);for(usize i=0;i<sizeof(Snapshot);i++)good=good&&a[i]==z[i];}
  for(u32 i=0;i<MaxLights;i++){const auto&light=snapshot.lights[i];good=good&&finite(light.position)&&finite(light.rgb)&&finite(light.axis)&&finite(light.radius)&&finite(light.cosInner)&&finite(light.cosOuter);}
  for(u32 i=0;i<42;i++)good=good&&finite(uniforms.values[i])&&(snapshot.dynamicMask||uniforms.values[i]==0.f);
  good=good&&uniforms.values[3]==snapshot.roleTag&&uniforms.values[41]==float(snapshot.spotMask);
  for(u32 i=0;i<3;i++){const auto&light=snapshot.lights[i];const u32 pos=8+i*6,spot=26+i*4;good=good&&uniforms.values[i]==light.radius&&uniforms.values[pos]==light.position.x&&uniforms.values[pos+1]==light.position.y&&uniforms.values[pos+2]==light.position.z&&uniforms.values[pos+3]==light.rgb.x&&uniforms.values[pos+4]==light.rgb.y&&uniforms.values[pos+5]==light.rgb.z&&uniforms.values[spot]==light.axis.x&&uniforms.values[spot+1]==light.axis.y&&uniforms.values[spot+2]==light.axis.z&&uniforms.values[spot+3]==light.cosOuter&&uniforms.values[38+i]==light.cosInner;}
  if(!good)++s.badSnapshots;
  s.event({3,b.program,b.ticket.generation,b.ticket.epoch,id,snapshot.dynamicMask,snapshot.spotMask,false});
 }
 static void original(void*user,const Ticket&t,u64 id)noexcept{auto&s=*static_cast<FakeSink*>(user);++s.originals;s.event({4,0,t.generation,t.epoch,id,0,0,false});}
 Sink callbacks()noexcept{return {this,build,retire,owned,original};}
};
struct State{Queue queue{};FakeSink sink{};Producer producer;Consumer consumer;
 State()noexcept:producer(queue,QualifiedSources,QualifiedSourceCount),consumer(queue,QualifiedSources,QualifiedSourceCount,sink.callbacks()){}
};
alignas(State)static u8 storage[sizeof(State)]{};static State*state{};
static bool reenterConsumer()noexcept{return state&&state->consumer.processOne();}
static u64 checks{},failures{},firstFailure{};
static void check(bool passed)noexcept{++checks;if(!passed){++failures;if(!firstFailure)firstFailure=checks;}}
static void reset()noexcept{state=new(storage)State();}
static void drain()noexcept{u32 n=0;while(state->consumer.processOne()){if(++n>QueueCapacity)break;}}
static InputSnapshot input(u64 frame=10,u64 entity=20)noexcept{
 InputSnapshot result{};result.frame=frame;result.targetEntity=entity;result.validMask=7;result.dynamicMask=7;result.spotMask=2;
 for(u32 i=0;i<3;i++){auto&light=result.lights[i];light.position={float(i),float(i+1),3};light.rgb={.8f,.7f,.6f};light.radius=20;light.axis={0,1,0};light.cosInner=.95f;light.cosOuter=.7f;light.role=i==1?LightRole::Spot:LightRole::Point;}return result;
}
static Ticket create(u64 object=1000,u32 source=0)noexcept{check(state->producer.create(object,QualifiedSources[source].candidate)==Submit::Queued);Ticket t{};check(state->producer.ticket(object,t));return t;}
static void draw(const Ticket&t,u64 id,const InputSnapshot&snapshot,GeometryRole role=GeometryRole::World3D,u64 frame=10,u64 entity=20)noexcept{
 auto scope=state->producer.scope(role,entity,frame);check(state->producer.draw(t,id,snapshot)==Submit::Queued);
}
EXPORT u32 RunDeterministic(){
 checks=failures=firstFailure=0;reset();check(state->consumer.configured());const auto t=create();const auto source=input();
 // Producer can enqueue a draw before the consumer has linked anything.
 draw(t,1,source);check(state->sink.builds==0&&state->sink.uploads==0);drain();check(state->sink.builds==1&&state->sink.uploads==1&&state->sink.last.dynamicMask==7&&state->sink.last.spotMask==2);
 // Original producer memory is overwritten after enqueue; value packet is immutable.
 auto changed=source;draw(t,2,changed);changed.lights[1].radius=0;changed.dynamicMask=0;drain();check(state->sink.last.lights[1].radius==20&&state->sink.last.dynamicMask==7);
 draw(t,3,source,GeometryRole::Other);drain();check(state->sink.last.dynamicMask==0&&state->consumer.statistics().zeroDraws==1);
 draw(t,4,source,GeometryRole::World3D,11,20);drain();check(state->sink.last.dynamicMask==0);
 draw(t,5,source,GeometryRole::World3D,10,21);drain();check(state->sink.last.dynamicMask==0);
 check(state->producer.enabled(false)==Submit::Queued);draw(t,6,source);drain();check(state->sink.last.dynamicMask==0&&state->consumer.ownedCount()==1&&!state->consumer.canDetach());
 check(state->producer.enabled(true)==Submit::Queued);draw(t,7,source);drain();check(state->sink.last.dynamicMask==7);
 {auto world=state->producer.scope(GeometryRole::World3D,20,10);{auto hud=state->producer.scope(GeometryRole::Other,0,0);check(state->producer.draw(t,8,source)==Submit::Queued);}check(state->producer.draw(t,9,source)==Submit::Queued);}drain();check(state->sink.events[(state->sink.eventCount-2)%2048].mask==0&&state->sink.last.dynamicMask==7);
 // Per-slot invalid values remove that slot and clear every one of its lanes.
 for(u32 field=0;field<12;field++){auto bad=source;auto&light=bad.lights[1];const float nan=__builtin_bit_cast(float,u32(0x7fc00000));
  if(field==0)light.position.x=nan;if(field==1)light.rgb.y=nan;if(field==2)light.radius=nan;if(field==3)light.radius=0;if(field==4)light.radius=4096.25f;if(field==5)light.axis={0,0,0};if(field==6)light.axis.z=nan;if(field==7)light.cosInner=nan;if(field==8)light.cosInner=.6f;if(field==9)light.cosOuter=-2;if(field==10)light.role=LightRole::Point;if(field==11)light.axis.x=__builtin_bit_cast(float,u32(0x7f800001));
  draw(t,100+field,bad);drain();check(state->sink.last.dynamicMask==5&&state->sink.last.spotMask==0&&state->sink.last.lights[1].radius==0&&state->sink.last.lights[1].axis.x==0);
 }
 for(u32 field=0;field<8;field++){auto bad=source;
  if(field==0)bad.validMask=.0005;if(field==1)bad.dynamicMask=8;if(field==2)bad.spotMask=-1;if(field==3)bad.spotMask=.9995;if(field==4)bad.dynamicMask=__builtin_bit_cast(double,u64(0x7ff0000000000000ull));if(field==5)bad.dynamicMask=2,bad.validMask=1;if(field==6)bad.spotMask=4,bad.dynamicMask=3;if(field==7)bad.materialDiffuse.z=__builtin_bit_cast(float,u32(0x7fc00000));
  draw(t,200+field,bad);drain();check(state->sink.last.dynamicMask==0);
 }
 // Rebuild same native-address token changes generation and retires first.
 const u64 uploads=state->sink.uploads;check(state->producer.create(t.object,QualifiedSources[1].candidate)==Submit::Queued);Ticket newer{};check(state->producer.ticket(t.object,newer)&&newer.generation!=t.generation);check(state->producer.draw(t,300,source)==Submit::RouteOriginal);draw(newer,301,source);drain();check(state->sink.retires==1&&state->sink.uploads==uploads+1);
 Command stale{};stale.kind=CommandKind::Draw;stale.draw.ticket=t;stale.draw.input=source;stale.draw.geometry={10,20,123,GeometryRole::World3D};state->consumer.execute(stale);check(state->sink.originals==1&&state->sink.uploads==uploads+1);
 // Tombstones forbid replayed Create after destruction/reused address.
 check(state->producer.destroy(newer)==Submit::Queued);drain();const u64 builds=state->sink.builds;Command replay{};replay.kind=CommandKind::Create;replay.ticket=newer;replay.sourceId=2;state->consumer.execute(replay);check(state->sink.builds==builds&&state->consumer.ownedCount()==0&&!state->consumer.canDetach());
 check(state->producer.requestDetach()==Submit::Queued&&!state->consumer.canDetach());check(state->producer.create(999,QualifiedSources[0].candidate)==Submit::Rejected&&state->producer.enabled(true)==Submit::Rejected&&state->producer.contextLoss()==Submit::Rejected);drain();check(state->consumer.canDetach());state->consumer.execute(replay);check(state->sink.builds==builds);
 // Failed link, wrong bytes/context/ownership/zero name never upload new data.
 for(u32 mode=1;mode<=5;mode++){reset();state->sink.mode=mode;const auto failed=create();draw(failed,mode,source);drain();check(state->sink.uploads==0&&state->sink.originals==1&&state->consumer.statistics().failedLinks==1&&state->consumer.ownedCount()==0);}
 reset();const auto first=create(100,0);drain();state->sink.mode=6;const auto second=create(200,1);draw(second,500,source);drain();check(state->consumer.ownedCount()==1&&state->consumer.statistics().duplicatePrograms==1&&state->sink.originals==1);draw(first,501,source);drain();check(state->sink.uploads==1);
 // Epoch changes revoke every ownership before any new-context draw.
 check(state->producer.contextLoss()==Submit::Queued);check(state->producer.draw(first,600,source)==Submit::RouteOriginal);const auto epoch2=create(100,0);state->sink.mode=0;draw(epoch2,601,source);drain();check(state->consumer.epoch()==2&&state->sink.retires==1&&state->sink.events[(state->sink.eventCount-3)%2048].lost&&state->sink.uploads==2);
 stale.draw.ticket=first;state->consumer.execute(stale);check(state->sink.originals==2);
 Command oldEnabled{};oldEnabled.kind=CommandKind::Enabled;oldEnabled.context=1;oldEnabled.enabled=false;state->consumer.execute(oldEnabled);draw(epoch2,602,source);drain();check(state->sink.last.dynamicMask==7);
 // Saturated queue preserves ONE deferred lifecycle mutation without overtaking.
 reset();const auto full=create();drain();for(u32 i=0;i<QueueCapacity;i++)draw(full,1000+i,source);
 check(state->producer.draw(full,9999,source)==Submit::RouteOriginal);check(state->producer.destroy(full)==Submit::DeferredControl&&state->producer.paused());
 check(state->producer.contextLoss()==Submit::DeferredControl&&state->producer.create(2000,QualifiedSources[1].candidate)==Submit::DeferredControl&&state->producer.enabled(false)==Submit::DeferredControl);
 check(state->producer.draw(full,10000,source)==Submit::RouteOriginal);Ticket blocked{};check(!state->producer.ticket(full.object,blocked));
 check(state->consumer.processOne());check(state->producer.flushControl()==Submit::Queued&&!state->producer.paused());check(!state->producer.ticket(full.object,blocked));drain();check(state->sink.uploads==QueueCapacity&&state->sink.retires==1&&!state->consumer.canDetach()&&state->consumer.epoch()==1);check(state->producer.requestDetach()==Submit::Queued);drain();check(state->consumer.canDetach());
 // Empty consumer with a not-yet-queued producer Create is NOT safe to detach.
 reset();for(u32 i=0;i<QueueCapacity;i++)check(state->producer.enabled(true)==Submit::Queued);
 check(state->producer.create(123,QualifiedSources[0].candidate)==Submit::DeferredControl);drain();check(!state->consumer.canDetach()&&state->producer.paused());check(state->producer.requestDetach()==Submit::DeferredControl);
 check(state->producer.flushControl()==Submit::Queued);drain();Ticket pendingCreate{};check(state->producer.ticket(123,pendingCreate)&&state->consumer.ownedCount()==1&&state->producer.requestDetach()==Submit::Rejected);check(state->producer.destroy(pendingCreate)==Submit::Queued);drain();check(state->producer.requestDetach()==Submit::Queued);drain();check(state->consumer.canDetach());
 // A deferred Quiesce itself blocks every new mutation and needs consumer ACK.
 reset();for(u32 i=0;i<QueueCapacity;i++)check(state->producer.enabled(true)==Submit::Queued);check(state->producer.requestDetach()==Submit::DeferredControl);check(state->producer.create(777,QualifiedSources[1].candidate)==Submit::DeferredControl);drain();check(!state->consumer.canDetach());check(state->producer.flushControl()==Submit::Queued&&!state->consumer.canDetach());drain();check(state->consumer.canDetach()&&state->producer.create(777,QualifiedSources[1].candidate)==Submit::Rejected);
 // Scope overflow zeros only the new pass and restores valid state on unwind.
 reset();const auto scoped=create();drain();
 {auto a=state->producer.scope(GeometryRole::World3D,20,10);auto b=state->producer.scope(GeometryRole::World3D,20,10);auto c=state->producer.scope(GeometryRole::World3D,20,10);auto d=state->producer.scope(GeometryRole::World3D,20,10);auto e=state->producer.scope(GeometryRole::World3D,20,10);auto f=state->producer.scope(GeometryRole::World3D,20,10);auto g=state->producer.scope(GeometryRole::World3D,20,10);auto h=state->producer.scope(GeometryRole::World3D,20,10);{auto overflow=state->producer.scope(GeometryRole::World3D,20,10);check(state->producer.draw(scoped,1,source)==Submit::Queued);}check(state->producer.draw(scoped,2,source)==Submit::Queued);}drain();check(state->sink.events[(state->sink.eventCount-2)%2048].mask==0&&state->sink.last.dynamicMask==7);
 // A callback cannot pump queued Destroy before its current owned draw returns.
 reset();const auto reentrant=create();drain();state->sink.attemptReentry=true;draw(reentrant,1,source);check(state->producer.destroy(reentrant)==Submit::Queued);drain();check(state->sink.reentrantAttempts==1&&state->sink.reentrantPumpAccepted==0&&state->sink.uploads==1&&state->sink.retires==1);check(state->sink.events[(state->sink.eventCount-2)%2048].kind==3&&state->sink.events[(state->sink.eventCount-1)%2048].kind==2);
 // Capacity limit never evicts a different live program.
 reset();for(u32 i=0;i<MaxPrograms;i++){create(1000+i,i%QualifiedSourceCount);drain();}check(state->producer.create(99999,QualifiedSources[0].candidate)==Submit::RouteOriginal&&state->consumer.ownedCount()==MaxPrograms);
 SourceIdentity unknown{};unknown.fragment.bytes[0]=42;check(state->producer.create(90000,unknown)==Submit::Rejected);check(state->sink.badSnapshots==0);
 return failures?1:0;
}
EXPORT u64 GetChecks(){return checks;}EXPORT u64 GetFailures(){return failures;}EXPORT u64 GetFirstFailure(){return firstFailure;}
EXPORT u64 GetSizeState(){return sizeof(State);}EXPORT u64 GetSizeCommand(){return sizeof(Command);}
EXPORT u64 GetSizeQueue(){return sizeof(Queue);}EXPORT u64 GetSizeProducer(){return sizeof(Producer);}EXPORT u64 GetSizeConsumer(){return sizeof(Consumer);}EXPORT u64 GetSizeSnapshot(){return sizeof(Snapshot);}EXPORT u64 GetSizeUniformPacket(){return sizeof(UniformPacket);}
EXPORT u64 GetEvents(){return state?state->sink.eventCount:0;}
EXPORT u64 GetEventField(u32 index,u32 field){if(!state||index>=2048)return 0;const auto&e=state->sink.events[index];switch(field){case 0:return e.kind;case 1:return e.program;case 2:return e.generation;case 3:return e.epoch;case 4:return e.draw;case 5:return e.mask;case 6:return e.spots;case 7:return e.lost;default:return 0;}}
// Host Python invokes these from two threads. ctypes CDLL releases its GIL.
static Ticket threadTicket{};static u64 produced{},consumed{},orderErrors{},expectedDraw{1};
EXPORT u32 BeginConcurrent(){reset();threadTicket=create(12345);drain();produced=consumed=orderErrors=0;expectedDraw=1;return failures?1:0;}
EXPORT u32 ProduceOne(u64 sequence){
 auto snapshot=input(sequence,20);snapshot.lights[0].position.x=float(sequence%10000);auto scope=state->producer.scope(GeometryRole::World3D,20,sequence);
 const Submit result=state->producer.draw(threadTicket,sequence,snapshot);if(result==Submit::Queued){++produced;return 1;}return 0;
}
EXPORT u32 ConsumeOne(){
 const u64 before=state->sink.uploads;if(!state->consumer.processOne())return 0;
 if(state->sink.uploads!=before+1){++orderErrors;return 2;}const auto&e=state->sink.events[(state->sink.eventCount-1)%2048];if(e.draw!=expectedDraw||e.mask!=7||state->sink.last.lights[0].position.x!=float(expectedDraw%10000))++orderErrors;++expectedDraw;++consumed;return 1;
}
EXPORT u64 ConcurrentValue(u32 index){switch(index){case 0:return produced;case 1:return consumed;case 2:return orderErrors;case 3:return state->sink.badSnapshots;case 4:return state->sink.originals;default:return 0;}}
