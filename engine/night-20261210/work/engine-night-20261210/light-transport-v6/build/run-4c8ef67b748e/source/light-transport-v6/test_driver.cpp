// Actual freestanding V6 core, finite/range admission and lifecycle tests.
#include "qualified_sources_v6.h"
using namespace rrp::night;
namespace base=rrp::night::lights;
using base::InputSnapshot;using base::GeometryLease;using base::GeometryRole;using base::Ticket;
using base::SourcePolicy;using base::SourceIdentity;using base::Submit;using base::LightRole;
using base::MaxPrograms;using base::QueueCapacity;using base::finite;using base::uniformPacket;
namespace v=rrp::night::lights::v6_transport;
using v::Producer;using v::Consumer;using v::Queue;using v::Command;using v::CommandKind;
using v::Sink;using v::DrawPacket;using v::DrawSubmission;using v::ProgramBinding;using v::LinkProof;
using v::QualifiedSources;using v::QualifiedSourceCount;using v::CameraAnchor;using v::ObjectAnchor;
using v::RelativeSnapshot;using v::RelativeUniformPacket;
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
static bool reenter()noexcept;
struct FakeSink{
 u64 builds{},retires{},uploads{},originals{},badSnapshots{},eventCount{},reentrantAttempts{},reentrantAccepted{};
 u32 nextProgram{100},mode{};bool attemptReentry{};Array<Event,2048>events{};
 RelativeSnapshot last{};RelativeUniformPacket lastPacket{};DrawPacket lastDraw{};
 void event(Event e)noexcept{events[eventCount%events.size()]=e;++eventCount;}
 static LinkProof build(void*user,const Ticket&t,const SourcePolicy&source)noexcept{
  auto&s=*static_cast<FakeSink*>(user);++s.builds;LinkProof p{s.nextProgram++,t.epoch,source.candidate,true,true};
  if(s.mode==1)p.linked=false;if(s.mode==2)p.actualCandidate.fragment.bytes[0]^=1;if(s.mode==3)++p.epoch;if(s.mode==4)p.exclusive=false;if(s.mode==5)p.program=0;if(s.mode==6)p.program=100;
  s.event({1,p.program,t.generation,t.epoch,0,0,0,false});return p;
 }
 static void retire(void*user,const ProgramBinding&b,bool lost)noexcept{auto&s=*static_cast<FakeSink*>(user);++s.retires;s.event({2,b.program,b.ticket.generation,b.ticket.epoch,0,0,0,lost});}
 static void owned(void*user,const ProgramBinding&b,const DrawPacket&draw,const RelativeSnapshot&snapshot,const RelativeUniformPacket&packet)noexcept{
  auto&s=*static_cast<FakeSink*>(user);++s.uploads;s.last=snapshot;s.lastPacket=packet;s.lastDraw=draw;
  bool good=finite(snapshot.lights.roleTag);for(u32 i=0;i<48;i++)good=good&&finite(packet.values[i])&&(snapshot.lights.dynamicMask||packet.values[i]==0.f);
  const auto original=uniformPacket(snapshot.lights);for(u32 i=0;i<42;i++)good=good&&__builtin_bit_cast(u32,packet.values[i])==__builtin_bit_cast(u32,original.values[i]);
  if(snapshot.lights.dynamicMask)good=good&&packet.values[42]==draw.camera.world.x&&packet.values[43]==draw.camera.world.y&&packet.values[44]==draw.camera.world.z;
  if(!good)++s.badSnapshots;
  if(s.attemptReentry){++s.reentrantAttempts;if(reenter())++s.reentrantAccepted;}
  s.event({3,b.program,b.ticket.generation,b.ticket.epoch,draw.drawId,snapshot.lights.dynamicMask,snapshot.lights.spotMask,false});
 }
 static void original(void*user,const Ticket&t,u64 id)noexcept{auto&s=*static_cast<FakeSink*>(user);++s.originals;s.event({4,0,t.generation,t.epoch,id,0,0,false});}
 Sink callbacks()noexcept{return {this,build,retire,owned,original};}
};
struct State{Queue queue{};FakeSink sink{};Producer producer;Consumer consumer;
 State()noexcept:producer(queue,QualifiedSources,QualifiedSourceCount),consumer(queue,QualifiedSources,QualifiedSourceCount,sink.callbacks()){}
};
alignas(State)static u8 storage[sizeof(State)]{};static State*state{};
static bool reenter()noexcept{return state&&state->consumer.processOne();}
static u64 checks{},failures{},firstFailure{};
static void check(bool passed)noexcept{++checks;if(!passed){++failures;if(!firstFailure)firstFailure=checks;}}
static void reset()noexcept{state=new(storage)State();}
static void drain()noexcept{u32 n=0;while(state->consumer.processOne()){if(++n>QueueCapacity)break;}}
static CameraAnchor camera(u64 serial=1,u64 epoch=1,u64 frame=10)noexcept{return {frame,epoch,serial,{-32768.f,16384.f,0.f}};}
static void setCamera(u64 serial=1)noexcept{check(state->producer.setCamera(camera(serial,state->producer.epoch()))==Submit::Queued);}
static InputSnapshot input()noexcept{
 InputSnapshot r{};r.frame=10;r.targetEntity=20;r.validMask=r.dynamicMask=7;r.spotMask=2;
 for(u32 i=0;i<3;i++){auto&l=r.lights[i];l.position={-32768.f+float(i),16384.f+float(i),3};l.rgb={.8f,.7f,.6f};l.radius=20;l.axis={0,0,-1};l.cosInner=.95f;l.cosOuter=.7f;l.role=i==1?LightRole::Spot:LightRole::Point;}return r;
}
static Ticket create(u64 object=1000,u32 source=0)noexcept{check(state->producer.create(object,QualifiedSources[source].candidate)==Submit::Queued);Ticket t{};check(state->producer.ticket(object,t));return t;}
static DrawSubmission submission(const Ticket&t,u64 id,const GeometryLease&g,const InputSnapshot&i)noexcept{
 DrawSubmission s{};s.input=i;CameraAnchor c{};check(state->producer.currentCamera(c));
 s.object={g.frame,t.epoch,g.entity,g.serial,{}};s.object.matrix[0]=s.object.matrix[5]=s.object.matrix[10]=s.object.matrix[15]=1;
 s.object.matrix[3]=c.world.x;s.object.matrix[7]=c.world.y;s.object.matrix[11]=c.world.z;
 s.range.ticket=t;s.range.drawId=id;s.range.cameraSerial=c.serial;s.range.meshRevision=7;s.range.materialRevision=9;s.range.meshDigest.bytes[0]=43;
 s.bounds.entity=g.entity;s.bounds.geometrySerial=g.serial;s.bounds.meshRevision=7;s.bounds.meshDigest=s.range.meshDigest;s.bounds.localAbs={1,1,1};
 s.raster.ticket=t;s.raster.frame=g.frame;s.raster.drawId=id;s.raster.geometrySerial=g.serial;s.raster.cameraSerial=c.serial;s.raster.meshRevision=7;s.raster.materialRevision=9;s.raster.meshDigest=s.range.meshDigest;
 s.raster.screenBarycentricL1=1;s.raster.clipWMinimum=s.raster.clipWMaximum=s.raster.perspectiveDenominatorAbsMinimum=1;s.raster.vertexBaseAbs=s.raster.vertexOutColorAbs=1;return s;
}
static void draw(const Ticket&t,u64 id,const InputSnapshot&i,GeometryRole role=GeometryRole::World3D)noexcept{
 auto scope=state->producer.scope(role,20,10);GeometryLease g{};check(state->producer.currentGeometry(g));const auto s=submission(t,id,g,i);check(state->producer.draw(t,id,s)==Submit::Queued);
}
static void invalidDraw(const Ticket&t,u64 id,u32 mutation,GeometryRole role=GeometryRole::World3D)noexcept{
 auto scope=state->producer.scope(role,20,10);GeometryLease g{};check(state->producer.currentGeometry(g));auto s=submission(t,id,g,input());
 const float nan=__builtin_bit_cast(float,u32(0x7fc00000));
 switch(mutation){
 case 0:++s.object.frame;break;case 1:++s.object.context;break;case 2:++s.object.entity;break;case 3:++s.object.geometrySerial;break;
 case 4:s.object.matrix[0]=nan;break;case 5:s.object.matrix[0]=65;break;case 6:s.object.matrix[12]=1;break;case 7:s.object.matrix[3]=1048577;break;
 case 8:++s.range.ticket.generation;break;case 9:++s.range.drawId;break;case 10:++s.range.cameraSerial;break;case 11:s.range.meshDigest={};break;
 case 12:++s.bounds.entity;break;case 13:++s.bounds.geometrySerial;break;case 14:++s.bounds.meshRevision;break;case 15:s.bounds.localAbs.x=4097;break;case 16:s.bounds.localAbs.y=-1;break;
 case 17:++s.raster.ticket.epoch;break;case 18:++s.raster.frame;break;case 19:++s.raster.drawId;break;case 20:++s.raster.geometrySerial;break;case 21:++s.raster.cameraSerial;break;case 22:++s.raster.materialRevision;break;
 case 23:s.raster.screenBarycentricL1=5;break;case 24:s.raster.clipWMinimum=0;break;case 25:s.raster.clipWMaximum=0;break;case 26:s.raster.perspectiveDenominatorAbsMinimum=0;break;case 27:s.raster.vertexBaseAbs=65537;break;case 28:s.raster.vertexOutColorAbs=2;break;
 case 29:s.raster.screenBarycentricL1=4;break;case 30:s.input.dynamicMask=.5;break;case 31:s.input.lights[1].axis.x=nan;break;case 32:s.input.lights[0].radius=nan;break;
 }
 check(state->producer.draw(t,id,s)==Submit::Queued);
}
EXPORT u32 RunDeterministic(){
 checks=failures=firstFailure=0;reset();check(state->consumer.configured());const auto t=create();check(state->producer.draw(t,1,DrawSubmission{})==Submit::RouteOriginal);setCamera();
 auto original=input();draw(t,1,original);original.lights[0].position.x=900;check(state->sink.uploads==0&&state->sink.builds==0);drain();check(state->sink.builds==1&&state->sink.uploads==1&&state->sink.last.lights.dynamicMask==7&&state->sink.last.lights.spotMask==2&&state->sink.last.lights.lights[0].position.x==-32768.f);
 check(state->sink.lastPacket.values[42]==-32768.f&&state->sink.lastPacket.values[43]==16384.f&&state->sink.lastPacket.values[45]==0.f);
 // The object matrix/certificates, as well as light inputs, are copied values.
 {auto scope=state->producer.scope(GeometryRole::World3D,20,10);GeometryLease g{};check(state->producer.currentGeometry(g));auto copied=submission(t,90,g,input());copied.object.matrix[3]=-32767.f;check(state->producer.draw(t,90,copied)==Submit::Queued);copied.object.matrix[3]=900;copied.range.meshDigest.bytes[0]=0;drain();check(state->sink.lastDraw.submission.object.matrix[3]==-32767.f&&state->sink.lastPacket.values[45]==1.f);}
 // Full fresh zero48 only for range-safe owned HUD/disabled/no-dynamic.
 draw(t,2,input(),GeometryRole::Other);drain();check(state->sink.last.lights.dynamicMask==0&&state->sink.uploads==3);
 check(state->producer.enabled(false)==Submit::Queued);draw(t,3,input());drain();check(state->sink.last.lights.dynamicMask==0&&state->sink.uploads==4);
 const u64 uploads=state->sink.uploads;for(u32 m=0;m<30;m++)invalidDraw(t,100+m,m);drain();check(state->sink.uploads==uploads&&state->sink.originals==30);
 check(state->producer.enabled(true)==Submit::Queued);for(u32 m=30;m<33;m++)invalidDraw(t,100+m,m);drain();check(state->sink.uploads==uploads&&state->sink.originals==33);
 // Valid role source payloads retain exact V4 first42 serialization.
 for(u32 i=0;i<100;i++){auto s=input();s.lights[1].axis={0,0,i&1?1.e10f:1.e-10f};draw(t,200+i,s);drain();check(state->sink.last.lights.spotMask==2&&state->sink.badSnapshots==0);}
 auto zero=input();zero.validMask=zero.dynamicMask=zero.spotMask=0;draw(t,301,zero);drain();check(state->sink.last.lights.dynamicMask==0);
 // Ordered camera change must precede its draw; duplicate/stale camera refused.
 auto c=camera(2);c.world.x=-30000;check(state->producer.setCamera(c)==Submit::Queued);draw(t,400,input());drain();check(state->sink.lastPacket.values[42]==-30000.f&&state->consumer.statistics().cameraUpdates==2);
 check(state->producer.setCamera(c)==Submit::Rejected);c.serial=3;c.frame=9;check(state->producer.setCamera(c)==Submit::Rejected);
 Command stale{};stale.kind=CommandKind::Draw;stale.draw=state->sink.lastDraw;stale.draw.camera.serial=1;const u64 before=state->sink.uploads;check(state->queue.push(stale));drain();check(state->sink.uploads==before&&state->consumer.statistics().staleCameraDraws==1);
 // Reused object+different source requires a new generation and rejects old draw.
 check(state->producer.create(t.object,QualifiedSources[1].candidate)==Submit::Queued);Ticket newer{};check(state->producer.ticket(t.object,newer)&&newer.generation>t.generation);check(state->producer.draw(t,500,DrawSubmission{})==Submit::RouteOriginal);draw(newer,501,input());drain();check(state->sink.retires==1&&state->sink.lastDraw.ticket.generation==newer.generation);
 stale.draw.ticket=t;check(state->queue.push(stale));drain();check(state->sink.uploads==before+1);
 check(state->producer.destroy(newer)==Submit::Queued);drain();Command replay{};replay.kind=CommandKind::Create;replay.ticket=newer;replay.sourceId=2;check(state->queue.push(replay));drain();check(state->consumer.ownedCount()==0);
 check(state->producer.requestDetach()==Submit::Queued);drain();check(state->consumer.canDetach()&&state->producer.setCamera(camera(4))==Submit::Rejected);
 // Link failure/wrong actual bytes/wrong epoch/shared/zero program never upload.
 for(u32 mode=1;mode<=5;mode++){reset();state->sink.mode=mode;const auto failed=create();setCamera();draw(failed,mode,input());drain();check(state->sink.uploads==0&&state->sink.originals==1&&state->consumer.statistics().failedLinks==1);}
 reset();const auto one=create(100,0);setCamera();drain();state->sink.mode=6;const auto two=create(200,1);draw(two,1,input());drain();check(state->consumer.ownedCount()==1&&state->sink.originals==1&&state->consumer.statistics().duplicatePrograms==1);draw(one,2,input());drain();check(state->sink.uploads==1);
 // Context revokes camera and every old-generation ownership.
 check(state->producer.contextLoss()==Submit::Queued);check(state->producer.draw(one,3,DrawSubmission{})==Submit::RouteOriginal);const auto next=create(100);state->sink.mode=0;setCamera();draw(next,4,input());drain();check(state->consumer.epoch()==2&&state->sink.retires==1&&state->sink.uploads==2&&state->sink.lastDraw.camera.context==2);
 // Saturated queue retains first Camera only; later intents require caller retry.
 reset();const auto full=create();setCamera();drain();for(u32 i=0;i<QueueCapacity;i++)draw(full,1000+i,input());
 check(state->producer.setCamera(camera(2))==Submit::DeferredControl&&state->producer.paused());check(state->producer.contextLoss()==Submit::DeferredControl&&state->producer.destroy(full)==Submit::DeferredControl&&state->producer.setCamera(camera(3))==Submit::DeferredControl);check(state->producer.draw(full,9999,DrawSubmission{})==Submit::RouteOriginal);
 check(state->consumer.processOne());check(state->producer.flushControl()==Submit::Queued);drain();CameraAnchor captured{};check(state->producer.currentCamera(captured)&&captured.serial==2&&state->consumer.epoch()==1&&state->consumer.ownedCount()==1&&state->sink.uploads==QueueCapacity);check(state->producer.destroy(full)==Submit::Queued);drain();check(state->producer.requestDetach()==Submit::Queued);drain();check(state->consumer.canDetach());
 // Deferred Quiesce is consumer ACK only, never inferred from an empty queue.
 reset();for(u32 i=0;i<QueueCapacity;i++)check(state->producer.enabled(true)==Submit::Queued);check(state->producer.requestDetach()==Submit::DeferredControl);check(state->producer.setCamera(camera())==Submit::DeferredControl);drain();check(!state->consumer.canDetach());check(state->producer.flushControl()==Submit::Queued&&!state->consumer.canDetach());drain();check(state->consumer.canDetach());
 // Scope overflow cannot certify the unconditional V6 vertex path.
 reset();const auto scoped=create();setCamera();drain();{auto a=state->producer.scope(GeometryRole::World3D,20,10);auto b=state->producer.scope(GeometryRole::World3D,20,10);auto c0=state->producer.scope(GeometryRole::World3D,20,10);auto d=state->producer.scope(GeometryRole::World3D,20,10);auto e=state->producer.scope(GeometryRole::World3D,20,10);auto f=state->producer.scope(GeometryRole::World3D,20,10);auto g=state->producer.scope(GeometryRole::World3D,20,10);auto h=state->producer.scope(GeometryRole::World3D,20,10);{auto overflow=state->producer.scope(GeometryRole::World3D,20,10);GeometryLease missing{};check(!state->producer.currentGeometry(missing));check(state->producer.draw(scoped,1,DrawSubmission{})==Submit::Queued);}GeometryLease restored{};check(state->producer.currentGeometry(restored));const auto valid=submission(scoped,2,restored,input());check(state->producer.draw(scoped,2,valid)==Submit::Queued);}drain();check(state->sink.originals==1&&state->sink.uploads==1);
 // Callback pump cannot execute queued Destroy during an immediate owned draw.
 reset();const auto active=create();setCamera();drain();state->sink.attemptReentry=true;draw(active,1,input());check(state->producer.destroy(active)==Submit::Queued);drain();check(state->sink.reentrantAttempts==1&&state->sink.reentrantAccepted==0&&state->sink.uploads==1&&state->sink.retires==1);
 // A geometry scope from an earlier context cannot certify the new epoch.
 reset();create();setCamera();drain();{auto oldScope=state->producer.scope(GeometryRole::World3D,20,10);check(state->producer.contextLoss()==Submit::Queued);const auto current=create();setCamera();GeometryLease absent{};check(!state->producer.currentGeometry(absent));check(state->producer.draw(current,950,DrawSubmission{})==Submit::Queued);drain();check(state->sink.uploads==0&&state->sink.originals==1);}draw(create(8000),951,input());drain();check(state->sink.uploads==1);
 reset();setCamera();for(u32 i=0;i<MaxPrograms;i++){create(2000+i,i%QualifiedSourceCount);drain();}check(state->producer.create(99999,QualifiedSources[0].candidate)==Submit::RouteOriginal&&state->consumer.ownedCount()==MaxPrograms);SourceIdentity unknown{};unknown.fragment.bytes[0]=1;check(state->producer.create(90000,unknown)==Submit::Rejected);check(state->sink.badSnapshots==0);
 return failures?1:0;
}
EXPORT u64 GetChecks(){return checks;}EXPORT u64 GetFailures(){return failures;}EXPORT u64 GetFirstFailure(){return firstFailure;}
EXPORT u64 GetSizeState(){return sizeof(State);}EXPORT u64 GetSizeCommand(){return sizeof(Command);}
EXPORT u64 GetEvents(){return state?state->sink.eventCount:0;}
EXPORT u64 GetEventField(u32 i,u32 f){if(!state||i>=2048)return 0;const auto&e=state->sink.events[i];switch(f){case 0:return e.kind;case 1:return e.program;case 2:return e.generation;case 3:return e.epoch;case 4:return e.draw;case 5:return e.mask;case 6:return e.spots;case 7:return e.lost;default:return 0;}}
static Ticket threadTicket{};static u64 produced{},consumed{},orderErrors{},expectedDraw{1};
EXPORT u32 BeginConcurrent(){checks=failures=firstFailure=0;reset();threadTicket=create(12345);setCamera();drain();produced=consumed=orderErrors=0;expectedDraw=1;return failures?1:0;}
EXPORT u32 ProduceOne(u64 sequence){
 auto i=input();i.lights[0].position.x=float(sequence%10000);auto scope=state->producer.scope(GeometryRole::World3D,20,10);GeometryLease g{};if(!state->producer.currentGeometry(g))return 0;const auto s=submission(threadTicket,sequence,g,i);const auto result=state->producer.draw(threadTicket,sequence,s);if(result==Submit::Queued){++produced;return 1;}return 0;
}
EXPORT u32 ConsumeOne(){
 const u64 before=state->sink.uploads;if(!state->consumer.processOne())return 0;if(state->sink.uploads!=before+1){++orderErrors;return 2;}const auto&e=state->sink.events[(state->sink.eventCount-1)%2048];if(e.draw!=expectedDraw||e.mask!=7||state->sink.last.lights.lights[0].position.x!=float(expectedDraw%10000)||state->sink.lastDraw.submission.range.drawId!=expectedDraw)++orderErrors;++expectedDraw;++consumed;return 1;
}
EXPORT u64 ConcurrentValue(u32 index){switch(index){case 0:return produced;case 1:return consumed;case 2:return orderErrors;case 3:return state->sink.badSnapshots;case 4:return state->sink.originals;default:return 0;}}
