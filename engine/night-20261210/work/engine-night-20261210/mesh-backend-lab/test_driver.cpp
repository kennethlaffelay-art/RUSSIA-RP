#include "../light-transport-v7/qualified_sources_v7.h"
#include "prepared_mesh.h"
#include "mesh_fixtures.h"
#include "../light-transport-v6/qualified_sources_v6.h"
using namespace rrp::night;namespace b=rrp::night::lights;namespace v=b::v7_backend;namespace core=b::v6_transport;namespace c=b::uniform_cache_v1;
#if defined(_WIN32)
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C" __attribute__((visibility("default")))
#endif
extern "C" void*memset(void*p,int x,usize n){auto*q=static_cast<u8*>(p);for(usize i=0;i<n;i++)q[i]=u8(x);return p;}
extern "C" void*memcpy(void*p,const void*s,usize n){auto*a=static_cast<u8*>(p);const auto*q=static_cast<const u8*>(s);for(usize i=0;i<n;i++)a[i]=q[i];return p;}
#if defined(_WIN32)
extern "C" int _fltused=0;
#endif
void*operator new(usize,void*p)noexcept{return p;}
struct Fake{
 v::Backend<2>*backend{};Array<c::Packet,256>gpu{};u32 next{100},bound{},mode{},writes{},binds{},draws{},originals{},retired{},bad{},failAt{},interruptAt{};bool bindFails{};
 static v::BuildResult build(void*user,const b::Ticket&t,const b::SourcePolicy&p)noexcept{auto&s=*static_cast<Fake*>(user);v::BuildResult r{};r.proof={s.next++,t.epoch,p.candidate,true,true};if(s.mode==1)r.proof.linked=false;if(s.mode==2)r.proof.actualCandidate.fragment.bytes[0]^=1;if(s.mode==3)++r.proof.epoch;if(s.mode==4)r.proof.exclusive=false;if(s.mode==5)r.proof.program=0;if(s.mode==6)r.proof.program=100;for(u32 i=0;i<14;i++)r.locations[i]=100+c::i32(i);if(s.mode==7)r.locations[0]=r.locations[1];return r;}
 static void retire(void*user,const core::ProgramBinding&,bool)noexcept{++static_cast<Fake*>(user)->retired;}
 static bool bind(void*user,const core::ProgramBinding&p)noexcept{auto&s=*static_cast<Fake*>(user);++s.binds;if(s.bindFails)return false;s.bound=p.program;return true;}
 static bool write(void*user,const core::ProgramBinding&p,c::i32 loc,const b::UniformLayout&layout,const float*values)noexcept{auto&s=*static_cast<Fake*>(user);++s.writes;if(s.bound!=p.program||p.program>=256||loc<0){++s.bad;return false;}for(u32 i=0;i<layout.components;i++)s.gpu[p.program].values[layout.offset+i]=values[i];if(s.writes==s.interruptAt)s.backend->invalidateAll();return s.writes!=s.failAt;}
 static void draw(void*user,const core::ProgramBinding&p,const core::DrawPacket&,const b::relative_v6::RelativeSnapshot&,const c::Packet&packet)noexcept{auto&s=*static_cast<Fake*>(user);++s.draws;if(s.bound!=p.program)++s.bad;for(u32 i=0;i<48;i++)if(__builtin_bit_cast(u32,s.gpu[p.program].values[i])!=__builtin_bit_cast(u32,packet.values[i]))++s.bad;}
 static void original(void*user,const b::Ticket&,u64)noexcept{auto&s=*static_cast<Fake*>(user);++s.originals;s.bound=999;}
 v::Hooks hooks()noexcept{return {this,build,retire,bind,write,draw,original};}
};
struct State{Fake sink{};v::Backend<2>backend;State()noexcept:backend(v::QualifiedSources,v::QualifiedSourceCount,sink.hooks()){sink.backend=&backend;}};
alignas(State)static u8 storage[sizeof(State)]{};static State*state{};static u64 checks{},failures{},firstFailure{};static rrp::night::mesh_backend_lab::PreparedMesh prepared[4]{};
static void check(bool p)noexcept{++checks;if(!p){++failures;if(!firstFailure)firstFailure=checks;}}
static void reset()noexcept{state=new(storage)State();}
static core::Producer&producer()noexcept{return state->backend.producer();}
static void drain()noexcept{u32 n=0;while(state->backend.processOne())if(++n>128)break;}
static b::Ticket create(u64 object=1000,u32 source=0)noexcept{check(producer().create(object,v::QualifiedSources[source].candidate)==b::Submit::Queued);b::Ticket t{};check(producer().ticket(object,t));return t;}
static void camera(u64 serial=1)noexcept{check(producer().setCamera({10,producer().epoch(),serial,{0,0,0}})==b::Submit::Queued);}
static void draw(const b::Ticket&t,u64 id,float origin=0,b::GeometryRole role=b::GeometryRole::World3D,u32 fault=0)noexcept{
 auto scope=producer().scope(role,20,10);b::GeometryLease g{};check(producer().currentGeometry(g));b::relative_v6::CameraAnchor cam{};check(producer().currentCamera(cam));core::DrawSubmission s{};s.input.frame=10;s.input.targetEntity=20;s.input.validMask=s.input.dynamicMask=7;s.input.spotMask=2;s.input.materialDiffuse={.8f,.7f,.6f};for(u32 i=0;i<3;i++){auto&l=s.input.lights[i];l.position={float(i),float(i+1),3};l.rgb={.8f,.7f,.6f};l.radius=20;l.axis={.2f,.3f,-1};l.cosInner=.95f;l.cosOuter=.7f;l.role=i==1?b::LightRole::Spot:b::LightRole::Point;}
 s.object={10,t.epoch,20,g.serial,{}};s.object.matrix[0]=s.object.matrix[5]=s.object.matrix[10]=s.object.matrix[15]=1;s.object.matrix[3]=origin;const auto computed=prepared[0].forDraw(g);check(computed.accepted);s.bounds=computed.bounds;s.range.ticket=t;s.range.drawId=id;s.range.cameraSerial=cam.serial;s.range.meshRevision=s.bounds.meshRevision;s.range.materialRevision=1;s.range.meshDigest=s.bounds.meshDigest;s.raster.ticket=t;s.raster.frame=10;s.raster.drawId=id;s.raster.geometrySerial=g.serial;s.raster.cameraSerial=cam.serial;s.raster.meshRevision=s.raster.materialRevision=1;s.raster.meshDigest=s.range.meshDigest;s.raster.screenBarycentricL1=2;s.raster.clipWMinimum=s.raster.clipWMaximum=s.raster.perspectiveDenominatorAbsMinimum=1;s.raster.vertexBaseAbs=s.raster.vertexOutColorAbs=1;if(fault)s.object.matrix[0]=__builtin_bit_cast(float,u32(0x7fc00000));check(producer().draw(t,id,s)==b::Submit::Queued);
}
EXPORT u32 RunDeterministic(){
 checks=failures=firstFailure=0;
 namespace m=rrp::night::mesh_bounds_v1;namespace lab=rrp::night::mesh_backend_lab;
 for(u32 n=0;n<4;n++){const auto&f=meshFixtures[n];prepared[n]=lab::PreparedMesh::prepare({f.vertex,f.vertexBytes,f.positionOffset,f.stride,3},{f.index,f.indexBytes,f.indexOffset,f.indexCount},{static_cast<m::DrawMode>(f.mode),0,3},n+1);check(prepared[n].ready());check(prepared[n].vertexBytes().data==f.vertex&&prepared[n].vertexBytes().size==f.vertexBytes);const auto expected=v::digest(f.semanticSHA),storageDigest=v::digest(f.vertexSHA);for(u32 j=0;j<32;j++){check(prepared[n].computed().semanticSHA256.bytes[j]==expected.bytes[j]);check(prepared[n].vertexSHA().bytes[j]==storageDigest.bytes[j]);}check(prepared[n].computed().localAbs.x==.8f&&prepared[n].computed().localAbs.y==.8f&&prepared[n].computed().localAbs.z==0.f);const auto bound=prepared[n].forDraw({10,20,900+n,b::GeometryRole::World3D});check(bound.accepted&&bound.bounds.meshRevision==n+1&&bound.bounds.geometrySerial==900+n);}
 for(u32 j=0;j<32;j++){check(prepared[0].computed().semanticSHA256.bytes[j]==prepared[1].computed().semanticSHA256.bytes[j]);check(prepared[2].computed().semanticSHA256.bytes[j]==prepared[3].computed().semanticSHA256.bytes[j]);}
 const auto&f=meshFixtures[0];for(u32 n=0;n<8;n++){m::PositionSpan p{f.vertex,f.vertexBytes,0,36,3};m::IndexSpan idx{};m::DrawRange d{m::DrawMode::Arrays,0,3};u64 rev=1;switch(n){case 0:p.data=nullptr;break;case 1:p.byteLength=11;break;case 2:p.offset=~u64(0);break;case 3:p.stride=11;break;case 4:p.vertexCount=4;break;case 5:d.mode=static_cast<m::DrawMode>(7);break;case 6:rev=0;break;case 7:d.count=2;break;}const auto rejected=lab::PreparedMesh::prepare(p,idx,d,rev);check(!rejected.ready()&&!rejected.vertexBytes().data&&!rejected.indexBytes().data&&!rejected.forDraw({10,20,1,b::GeometryRole::World3D}).accepted);}
 u8 broken[108]{};for(u32 j=0;j<108;j++)broken[j]=f.vertex[j];broken[0]=0;broken[1]=0;broken[2]=0xc0;broken[3]=0x7f;check(!lab::PreparedMesh::prepare({broken,108,0,36,3},{},{m::DrawMode::Arrays,0,3},1).ready());const u8 badIndex[]{3,0,1,0,2,0};check(!lab::PreparedMesh::prepare({f.vertex,f.vertexBytes,0,36,3},{badIndex,6,0,3},{m::DrawMode::ElementsU16,0,3},1).ready());
 reset();check(state->backend.configured());const auto t=create();camera();draw(t,1);drain();check(state->sink.draws==1&&state->sink.writes==14&&state->sink.binds==1&&state->sink.bad==0);
 state->sink.bound=888;draw(t,2);drain();check(state->sink.draws==2&&state->sink.writes==14&&state->sink.binds==2&&state->sink.bound==100&&state->backend.lastUpload().writes==0);
 draw(t,3,.125f);drain();check(state->backend.lastUpload().writes==1&&state->sink.writes==15&&state->sink.bad==0);
 // Owned HUD/off residents zero all48; no stale values on a hit/re-enable.
 draw(t,4,0,b::GeometryRole::Other);drain();check(state->backend.lastUpload().drawReady());const u32 zeroWrites=state->sink.writes;draw(t,5,0,b::GeometryRole::Other);drain();check(state->sink.writes==zeroWrites);check(producer().enabled(false)==b::Submit::Queued);draw(t,6);drain();check(state->sink.writes==zeroWrites);check(producer().enabled(true)==b::Submit::Queued);draw(t,7);drain();check(state->sink.writes>zeroWrites&&state->sink.bad==0);
 // Partial cache failure never calls candidate draw; next accepted draw fresh14.
 const u32 before=state->sink.draws;state->backend.invalidateAll();state->sink.failAt=state->sink.writes+3;draw(t,8);drain();check(state->sink.draws==before&&state->sink.originals==1&&state->backend.lastUpload().status==c::Status::FailedWrite);state->sink.failAt=0;draw(t,9);drain();check(state->sink.draws==before+1&&state->backend.lastUpload().writes==14);
 state->sink.bindFails=true;draw(t,10);drain();check(state->sink.originals==2&&state->sink.draws==before+1);state->sink.bindFails=false;draw(t,11);drain();check(state->backend.lastUpload().writes==14);
 state->backend.invalidateAll();state->sink.interruptAt=state->sink.writes+2;const u32 prior=state->sink.draws;draw(t,12);drain();check(state->sink.draws==prior&&state->sink.originals==3&&state->backend.lastUpload().status==c::Status::Interrupted);state->sink.interruptAt=0;draw(t,13);drain();check(state->backend.lastUpload().writes==14);
 // Invalid geometry remains in frozen core gate, before bind/cache/write.
 const u32 binds=state->sink.binds,writes=state->sink.writes;draw(t,14,0,b::GeometryRole::Other,1);drain();check(state->sink.binds==binds&&state->sink.writes==writes&&state->sink.originals==4);
 // Two cached programs plus a third at capacity; every draw still happens.
 const auto second=create(2000,1),third=create(3000,2);draw(second,20);draw(third,21);drain();draw(third,22);drain();check(state->backend.lastUpload().status==c::Status::UncachedCapacity&&state->backend.lastUpload().writes==14);draw(t,23);drain();check(state->backend.lastUpload().writes==0);
 // Generation/context transition rebuild locations, cold cache; old tickets stop.
 check(producer().create(t.object,v::QualifiedSources[0].candidate)==b::Submit::Queued);b::Ticket newer{};check(producer().ticket(t.object,newer)&&newer.generation>t.generation);check(producer().draw(t,30,core::DrawSubmission{})==b::Submit::RouteOriginal);draw(newer,31);drain();check(state->backend.lastUpload().writes==14&&state->sink.retired==1);
 check(producer().contextLoss()==b::Submit::Queued);const auto next=create();camera();draw(next,32);drain();check(state->backend.lastUpload().writes==14&&state->backend.coreStatistics().contextLosses==1);check(producer().destroy(next)==b::Submit::Queued);drain();check(producer().requestDetach()==b::Submit::Queued);drain();check(state->backend.canDetach());
 // Every exact V7 policy is accepted by the supplied policy, V6 default rejects.
 for(u32 n=0;n<12;n++){reset();auto one=create(1000+n,n);camera();draw(one,100+n);drain();check(state->sink.draws==1&&state->sink.writes==14&&state->sink.bad==0);}
 {alignas(core::Queue)static u8 qs[sizeof(core::Queue)]{};alignas(core::Producer)static u8 ps[sizeof(core::Producer)]{};auto*q=new(qs)core::Queue();auto*old=new(ps)core::Producer(*q,core::QualifiedSources,core::QualifiedSourceCount);for(u32 n=0;n<12;n++)check(old->create(100+n,v::QualifiedSources[n].candidate)==b::Submit::Rejected);check(q->empty());}
 for(u32 mode=1;mode<=7;mode++){reset();state->sink.mode=mode;const auto failed=create();camera();draw(failed,200+mode);drain();if(mode==6)check(state->sink.draws==1);else check(state->sink.draws==0&&state->sink.writes==0&&state->sink.originals==1);}
 reset();const auto live=create();camera();drain();state->sink.mode=6;const auto duplicate=create(2222,0);draw(duplicate,300);drain();check(state->sink.originals==1&&state->sink.writes==0&&state->backend.coreStatistics().duplicatePrograms==1);draw(live,301);drain();check(state->sink.draws==1&&state->sink.bad==0);
 check(state->sink.bad==0);return failures?1:0;
}
EXPORT u64 GetChecks(){return checks;}EXPORT u64 GetFailures(){return failures;}EXPORT u64 GetFirstFailure(){return firstFailure;}
EXPORT u64 GetSizeState(){return sizeof(State);}EXPORT u64 GetSizeCommand(){return sizeof(core::Command);}EXPORT u64 GetSizeCache(){return sizeof(c::Cache<64>);}
