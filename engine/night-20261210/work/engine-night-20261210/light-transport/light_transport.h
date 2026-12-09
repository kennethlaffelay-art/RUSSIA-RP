#pragma once
#include "bounded_storage.h"
namespace rrp::night::lights {
constexpr u32 MaxLights=3,MaxPrograms=64,QueueCapacity=128,MaxScopes=8;
struct Vec3{float x{},y{},z{};};
struct Digest{Array<u8,32> bytes{};};
inline bool equal(const Digest&a,const Digest&b)noexcept{for(usize i=0;i<32;i++)if(a.bytes[i]!=b.bytes[i])return false;return true;}
struct SourceIdentity{Digest vertex{},fragment{};};
inline bool equal(const SourceIdentity&a,const SourceIdentity&b)noexcept{return equal(a.vertex,b.vertex)&&equal(a.fragment,b.fragment);}
struct SourcePolicy{u32 id{};SourceIdentity candidate{},baseline{};};
enum class LightRole:u32{None=0,Point=1,Spot=2};
enum class GeometryRole:u32{Other=0,World3D=1};
enum class Submit:u32{Queued=0,RouteOriginal=1,DeferredControl=2,Rejected=3};
struct Ticket{u64 object{},generation{},epoch{};u32 slot{};};
inline bool equal(const Ticket&a,const Ticket&b)noexcept{return a.object==b.object&&a.generation==b.generation&&a.epoch==b.epoch&&a.slot==b.slot;}
struct InputLight{Vec3 position{},rgb{},axis{};float radius{},cosInner{},cosOuter{};LightRole role{LightRole::None};};
struct InputSnapshot{
 u64 frame{},targetEntity{};
 // Double input deliberately validates a deserialized mask before integer cast.
 double validMask{},dynamicMask{},spotMask{};
 Vec3 materialDiffuse{1,1,1};Array<InputLight,MaxLights> lights{};
};
struct Snapshot{
 u8 validMask{},dynamicMask{},spotMask{};float roleTag{};
 Vec3 materialDiffuse{};Array<InputLight,MaxLights> lights{};
};
struct UniformPacket{Array<float,42>values{};};
struct UniformLayout{const char*name;u32 offset,components;};
// Logical GLSL objects for our exclusive program. These are NOT native uniform IDs.
static constexpr UniformLayout UniformLayouts[12]={
 {"MaterialEmissive",0,4},{"MaterialDiffuse",4,4},
 {"DirLightDirection",8,3},{"DirLightDiffuseColor",11,3},
 {"DirLight2Direction",14,3},{"DirLight2DiffuseColor",17,3},
 {"DirLight3Direction",20,3},{"DirLight3DiffuseColor",23,3},
 {"rrpH_Spot1",26,4},{"rrpH_Spot2",30,4},{"rrpH_Spot3",34,4},{"rrpH_Cone",38,4}
};
inline UniformPacket uniformPacket(const Snapshot&snapshot)noexcept{
 UniformPacket packet{};if(!snapshot.dynamicMask)return packet;
 packet.values[3]=snapshot.roleTag;packet.values[4]=snapshot.materialDiffuse.x;packet.values[5]=snapshot.materialDiffuse.y;packet.values[6]=snapshot.materialDiffuse.z;packet.values[7]=1.f;
 for(u32 i=0;i<MaxLights;i++){
  const auto&light=snapshot.lights[i];packet.values[i]=light.radius;
  const u32 offset=8+i*6;packet.values[offset]=light.position.x;packet.values[offset+1]=light.position.y;packet.values[offset+2]=light.position.z;packet.values[offset+3]=light.rgb.x;packet.values[offset+4]=light.rgb.y;packet.values[offset+5]=light.rgb.z;
  const u32 spot=26+i*4;packet.values[spot]=light.axis.x;packet.values[spot+1]=light.axis.y;packet.values[spot+2]=light.axis.z;packet.values[spot+3]=light.cosOuter;packet.values[38+i]=light.cosInner;
 }
 packet.values[41]=float(snapshot.spotMask);return packet;
}
struct GeometryLease{u64 frame{},entity{},serial{};GeometryRole role{GeometryRole::Other};};
struct DrawPacket{Ticket ticket{};u64 drawId{};GeometryLease geometry{};InputSnapshot input{};};
enum class CommandKind:u32{Create=1,Destroy=2,Draw=3,Enabled=4,Context=5,Quiesce=6};
struct Command{CommandKind kind{};Ticket ticket{};u32 sourceId{};u64 context{};bool enabled{};DrawPacket draw{};};
using Queue=SpscQueue<Command,QueueCapacity>;
static_assert(__is_trivially_copyable(Command),"Command is an immutable value packet");

inline bool finite(float v)noexcept{return (__builtin_bit_cast(u32,v)&0x7f800000u)!=0x7f800000u;}
inline bool finite(double v)noexcept{return (__builtin_bit_cast(u64,v)&0x7ff0000000000000ull)!=0x7ff0000000000000ull;}
inline float abs(float v)noexcept{return v<0?-v:v;}
inline float max(float a,float b)noexcept{return a>b?a:b;}
inline bool finite(Vec3 v)noexcept{return finite(v.x)&&finite(v.y)&&finite(v.z);}
inline bool within(Vec3 v,float bound)noexcept{return finite(v)&&abs(v.x)<=bound&&abs(v.y)<=bound&&abs(v.z)<=bound;}
inline bool mask(double n,u8&result)noexcept{
 if(!finite(n)||n<0||n>7)return false;
 const u8 value=static_cast<u8>(n);if(n!=value)return false;result=value;return true;
}
inline const SourcePolicy* policy(const SourcePolicy*policies,u32 count,u32 id)noexcept{
 if(!policies||!id||count>32)return nullptr;
 for(u32 i=0;i<count;i++)if(policies[i].id==id)return policies+i;return nullptr;
}
// Every output lane is zero-initialized. Invalid sources cannot retain stale data.
inline Snapshot canonicalize(const InputSnapshot&input,const GeometryLease&geometry)noexcept{
 Snapshot out{};u8 valid=0,dynamic=0,spots=0;
 if(geometry.role!=GeometryRole::World3D||!geometry.entity||!geometry.frame||!geometry.serial||
    geometry.frame!=input.frame||geometry.entity!=input.targetEntity||
    !mask(input.validMask,valid)||!mask(input.dynamicMask,dynamic)||!mask(input.spotMask,spots)||
    (dynamic&~valid)||(spots&~dynamic)||!within(input.materialDiffuse,4.f))return out;
 out.materialDiffuse={max(input.materialDiffuse.x,0.f),max(input.materialDiffuse.y,0.f),max(input.materialDiffuse.z,0.f)};
 for(u32 i=0;i<MaxLights;i++){
  const u8 bit=u8(1u<<i);if(!(dynamic&bit))continue;const auto&source=input.lights[i];
  bool ok=within(source.position,1048576.f)&&within(source.rgb,16.f)&&finite(source.radius)&&source.radius>1.e-4f&&source.radius<=4096.f;
  const bool spot=(spots&bit)!=0;
  ok=ok&&(spot?source.role==LightRole::Spot:source.role==LightRole::Point);
  if(spot){
   ok=ok&&finite(source.axis)&&finite(source.cosInner)&&finite(source.cosOuter);
   if(ok){const float scale=max(max(abs(source.axis.x),abs(source.axis.y)),abs(source.axis.z));
    ok=scale>1.e-12f&&scale<=1.e12f&&source.cosOuter>=-1.f&&source.cosInner<=1.f&&source.cosInner-source.cosOuter>=1.e-4f;
   }
  }
  if(!ok)continue;
  InputLight light{};light.position=source.position;light.rgb={max(source.rgb.x,0.f),max(source.rgb.y,0.f),max(source.rgb.z,0.f)};light.radius=source.radius;light.role=source.role;
  if(light.rgb.x==0&&light.rgb.y==0&&light.rgb.z==0)continue;
  if(spot){light.axis=source.axis;light.cosInner=source.cosInner;light.cosOuter=source.cosOuter;out.spotMask|=bit;}
  out.lights[i]=light;out.validMask|=bit;out.dynamicMask|=bit;
 }
 if(!out.dynamicMask)return Snapshot{};
 out.roleTag=-float(1u+out.dynamicMask+8u*out.validMask)/128.f;return out;
}

struct ProducerEntry{Ticket ticket{};u32 sourceId{};bool active{};};
struct ScopeEntry{GeometryLease lease{};bool overflow{};};
class Producer;
class GeometryScope{
 Producer*producer_{};u64 serial_{};bool overflow_{};
 friend class Producer;
 GeometryScope(Producer*p,u64 serial,bool overflow)noexcept:producer_(p),serial_(serial),overflow_(overflow){}
public:
 GeometryScope()noexcept=default;
 GeometryScope(const GeometryScope&)=delete;GeometryScope&operator=(const GeometryScope&)=delete;
 GeometryScope(GeometryScope&&other)noexcept:producer_(other.producer_),serial_(other.serial_),overflow_(other.overflow_){other.producer_=nullptr;}
 ~GeometryScope()noexcept;
};
class Producer{
 Queue&queue_;const SourcePolicy*policies_;u32 policyCount_;
 Array<ProducerEntry,MaxPrograms>entries_{};Array<ScopeEntry,MaxScopes>scopes_{};
 u64 epoch_{1},nextGeneration_{1},nextScope_{1};u32 depth_{},overflowDepth_{};bool scopePoisoned_{};
 bool pending_{};Command pendingCommand_{};bool exhausted_{},quiesced_{};
 friend class GeometryScope;
 void endScope(u64 serial,bool overflow)noexcept{
  if(overflow){if(overflowDepth_)--overflowDepth_;else scopePoisoned_=true;}
  else if(depth_&&scopes_[depth_-1].lease.serial==serial){scopes_[--depth_]={};}
  else scopePoisoned_=true;
  if(depth_==0&&overflowDepth_==0)scopePoisoned_=false;
 }
 void applyLocal(const Command&command)noexcept{
  if(command.kind==CommandKind::Create)entries_[command.ticket.slot]={command.ticket,command.sourceId,true};
  else if(command.kind==CommandKind::Destroy)entries_[command.ticket.slot]={};
  else if(command.kind==CommandKind::Context){epoch_=command.context;for(u32 i=0;i<MaxPrograms;i++)entries_[i]={};}
  else if(command.kind==CommandKind::Quiesce)quiesced_=true;
 }
 Submit control(const Command&command)noexcept{
  if(pending_)return Submit::DeferredControl;
  pendingCommand_=command;pending_=true;return flushControl();
 }
public:
 Producer(Queue&queue,const SourcePolicy*policies,u32 count)noexcept:queue_(queue),policies_(policies),policyCount_(count){}
 Submit flushControl()noexcept{
  if(!pending_)return Submit::Queued;
  if(!queue_.push(pendingCommand_))return Submit::DeferredControl;
  applyLocal(pendingCommand_);pendingCommand_={};pending_=false;return Submit::Queued;
 }
 bool paused()const noexcept{return pending_;}
 u64 epoch()const noexcept{return epoch_;}
 bool ticket(u64 object,Ticket&out)const noexcept{
  if(pending_||quiesced_||!object)return false;
  for(u32 i=0;i<MaxPrograms;i++)if(entries_[i].active&&entries_[i].ticket.object==object){out=entries_[i].ticket;return true;}return false;
 }
 Submit create(u64 object,const SourceIdentity&identity)noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_||exhausted_||!object||!policies_||!policyCount_||policyCount_>32)return Submit::Rejected;
  const SourcePolicy*selected=nullptr;
  for(u32 i=0;i<policyCount_;i++)if(policies_[i].id&&equal(policies_[i].candidate,identity)){selected=policies_+i;break;}
  if(!selected)return Submit::Rejected;
  u32 slot=MaxPrograms;
  for(u32 i=0;i<MaxPrograms;i++)if(entries_[i].active&&entries_[i].ticket.object==object){slot=i;break;}
  if(slot==MaxPrograms)for(u32 i=0;i<MaxPrograms;i++)if(!entries_[i].active){slot=i;break;}
  if(slot==MaxPrograms)return Submit::RouteOriginal;
  if(nextGeneration_==~u64(0)){exhausted_=true;return Submit::Rejected;}
  Command command{};command.kind=CommandKind::Create;command.sourceId=selected->id;command.ticket={object,nextGeneration_++,epoch_,slot};return control(command);
 }
 Submit destroy(const Ticket&ticket)noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_)return Submit::Rejected;
  if(ticket.slot>=MaxPrograms||!entries_[ticket.slot].active||!equal(entries_[ticket.slot].ticket,ticket))return Submit::Rejected;
  Command command{};command.kind=CommandKind::Destroy;command.ticket=ticket;return control(command);
 }
 Submit contextLoss()noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_)return Submit::Rejected;
  if(epoch_==~u64(0)){exhausted_=true;return Submit::Rejected;}
  Command command{};command.kind=CommandKind::Context;command.context=epoch_+1;return control(command);
 }
 Submit enabled(bool value)noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_)return Submit::Rejected;
  Command command{};command.kind=CommandKind::Enabled;command.context=epoch_;command.enabled=value;return control(command);
 }
 Submit requestDetach()noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_)return Submit::Rejected;
  for(u32 i=0;i<MaxPrograms;i++)if(entries_[i].active)return Submit::Rejected;
  Command command{};command.kind=CommandKind::Quiesce;command.context=epoch_;return control(command);
 }
 GeometryScope scope(GeometryRole role,u64 entity,u64 frame)noexcept{
  if(nextScope_==~u64(0)){scopePoisoned_=true;return GeometryScope(this,0,true);}
  const u64 serial=nextScope_++;
  if(depth_>=MaxScopes){++overflowDepth_;return GeometryScope(this,serial,true);}
  scopes_[depth_++]={{frame,entity,serial,role},false};return GeometryScope(this,serial,false);
 }
 Submit draw(const Ticket&ticket,u64 drawId,const InputSnapshot&input)noexcept{
  if(pending_||quiesced_)return Submit::RouteOriginal;
  if(ticket.slot>=MaxPrograms||!entries_[ticket.slot].active||!equal(entries_[ticket.slot].ticket,ticket))return Submit::RouteOriginal;
  Command command{};command.kind=CommandKind::Draw;command.draw.ticket=ticket;command.draw.drawId=drawId;command.draw.input=input;
  if(depth_&&!overflowDepth_&&!scopePoisoned_)command.draw.geometry=scopes_[depth_-1].lease;
  return queue_.push(command)?Submit::Queued:Submit::RouteOriginal;
 }
};
inline GeometryScope::~GeometryScope()noexcept{if(producer_)producer_->endScope(serial_,overflow_);}

struct LinkProof{u32 program{};u64 epoch{};SourceIdentity actualCandidate{};bool linked{},exclusive{};};
struct ProgramBinding{Ticket ticket{};u32 sourceId{},program{};};
struct Sink{
 void*user{};
 LinkProof(*build)(void*,const Ticket&,const SourcePolicy&)noexcept{};
 void(*retire)(void*,const ProgramBinding&,bool contextLost)noexcept{};
 void(*ownedDraw)(void*,const ProgramBinding&,u64 drawId,const Snapshot&,const UniformPacket&)noexcept{};
 void(*originalDraw)(void*,const Ticket&,u64 drawId)noexcept{};
};
struct ConsumerEntry{ProgramBinding binding{};bool live{},owned{};};
struct Statistics{u64 creates{},linked{},failedLinks{},duplicatePrograms{},retired{},ownedDraws{},zeroDraws{},originalDraws{},staleControls{},contextLosses{};};
class Consumer{
 Queue&queue_;const SourcePolicy*policies_;u32 policyCount_;Sink sink_;
 Array<ConsumerEntry,MaxPrograms>entries_{};Array<u64,MaxPrograms>lastGeneration_{};u64 epoch_{1};bool enabled_{true},quiesced_{},processing_{};Statistics statistics_{};
 void original(const DrawPacket&draw)noexcept{++statistics_.originalDraws;if(sink_.originalDraw)sink_.originalDraw(sink_.user,draw.ticket,draw.drawId);}
 void retire(ConsumerEntry&entry,bool lost)noexcept{
  if(entry.owned){++statistics_.retired;if(sink_.retire)sink_.retire(sink_.user,entry.binding,lost);}entry={};
 }
public:
 Consumer(Queue&queue,const SourcePolicy*policies,u32 count,Sink sink)noexcept:queue_(queue),policies_(policies),policyCount_(count),sink_(sink){}
 const Statistics&statistics()const noexcept{return statistics_;}
 u64 epoch()const noexcept{return epoch_;}
 bool configured()const noexcept{return policies_&&policyCount_&&policyCount_<=32&&sink_.build&&sink_.retire&&sink_.ownedDraw&&sink_.originalDraw;}
 u32 ownedCount()const noexcept{u32 count=0;for(u32 i=0;i<MaxPrograms;i++)count+=entries_[i].owned;return count;}
 bool canDetach()const noexcept{return quiesced_&&ownedCount()==0&&queue_.empty();}
private:
 void executeImpl(const Command&command)noexcept{
  if(command.kind==CommandKind::Quiesce){if(command.context!=epoch_||ownedCount()!=0){++statistics_.staleControls;return;}quiesced_=true;return;}
  if(quiesced_){if(command.kind==CommandKind::Draw)original(command.draw);else ++statistics_.staleControls;return;}
  if(command.kind==CommandKind::Enabled){if(command.context!=epoch_){++statistics_.staleControls;return;}enabled_=command.enabled;return;}
  if(command.kind==CommandKind::Context){
   if(epoch_==~u64(0)||!command.context||command.context!=epoch_+1){++statistics_.staleControls;return;}
   for(u32 i=0;i<MaxPrograms;i++)retire(entries_[i],true);epoch_=command.context;++statistics_.contextLosses;return;
  }
  if(command.kind==CommandKind::Create){
   const auto&t=command.ticket;
   if(t.slot>=MaxPrograms||!t.object||!t.generation||t.epoch!=epoch_){++statistics_.staleControls;return;}
   auto&entry=entries_[t.slot];
   if(t.generation<=lastGeneration_[t.slot]){++statistics_.staleControls;return;}lastGeneration_[t.slot]=t.generation;
   const auto*source=policy(policies_,policyCount_,command.sourceId);
   retire(entry,false);entry.live=true;entry.binding={t,command.sourceId,0};++statistics_.creates;
   if(!source||!configured()){++statistics_.failedLinks;return;}
   const LinkProof linked=sink_.build(sink_.user,t,*source);
   bool qualified=linked.program&&linked.linked&&linked.exclusive&&linked.epoch==epoch_&&equal(linked.actualCandidate,source->candidate);
   if(qualified)for(u32 i=0;i<MaxPrograms;i++)if(i!=t.slot&&entries_[i].owned&&entries_[i].binding.program==linked.program){qualified=false;++statistics_.duplicatePrograms;break;}
   if(!qualified){++statistics_.failedLinks;return;}
   entry.binding.program=linked.program;entry.owned=true;++statistics_.linked;return;
  }
  if(command.kind==CommandKind::Destroy){const auto&t=command.ticket;if(t.slot>=MaxPrograms||!entries_[t.slot].live||!equal(entries_[t.slot].binding.ticket,t)){++statistics_.staleControls;return;}retire(entries_[t.slot],false);return;}
  if(command.kind!=CommandKind::Draw){++statistics_.staleControls;return;}
  const auto&draw=command.draw;const auto&t=draw.ticket;
  if(t.slot>=MaxPrograms||t.epoch!=epoch_){original(draw);return;}
  const auto&entry=entries_[t.slot];
  if(!entry.live||!entry.owned||!equal(entry.binding.ticket,t)){original(draw);return;}
  const Snapshot snapshot=enabled_?canonicalize(draw.input,draw.geometry):Snapshot{};
  const UniformPacket uniforms=uniformPacket(snapshot);
  ++statistics_.ownedDraws;if(!snapshot.dynamicMask)++statistics_.zeroDraws;
  if(sink_.ownedDraw)sink_.ownedDraw(sink_.user,entry.binding,draw.drawId,snapshot,uniforms);
 }
public:
 // Must run on ONE context-owning consumer thread, including all link callbacks.
 // Nested callback pumps cannot consume a later lifecycle command mid-draw.
 void execute(const Command&command)noexcept{if(processing_)return;processing_=true;executeImpl(command);processing_=false;}
 bool processOne()noexcept{if(processing_)return false;Command command{};if(!queue_.pop(command))return false;execute(command);return true;}
};
}
