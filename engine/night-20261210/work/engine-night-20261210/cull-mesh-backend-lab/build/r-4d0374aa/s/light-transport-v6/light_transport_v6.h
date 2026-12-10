#pragma once
// NEW OFFLAB V6 component. Lifecycle derived from frozen V4 dcb64ea6; see provenance.
// V4 types/storage are read-only prerequisites; this has a separate queue and ABI.
#include "../light-transport/light_transport.h"
#include "../lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h"
namespace rrp::night::lights::v6_transport {
using relative_v6::CameraAnchor;using relative_v6::ObjectAnchor;
using relative_v6::RelativeSnapshot;using relative_v6::RelativeUniformPacket;
using relative_v6::range_v1::DrawRangeLease;using relative_v6::range_v1::GeometryBounds;
using relative_v6::range_v1::RasterEnvelope;using relative_v6::range_v1::RangeResult;
using relative_v6::range_v1::validateRange;
inline bool equalCamera(const CameraAnchor&a,const CameraAnchor&b)noexcept{return a.frame==b.frame&&a.context==b.context&&a.serial==b.serial&&a.world.x==b.world.x&&a.world.y==b.world.y&&a.world.z==b.world.z;}
struct DrawSubmission{InputSnapshot input{};ObjectAnchor object{};DrawRangeLease range{};GeometryBounds bounds{};RasterEnvelope raster{};};
struct DrawPacket{Ticket ticket{};u64 drawId{};GeometryLease geometry{};CameraAnchor camera{};DrawSubmission submission{};};
enum class CommandKind:u32{Create=1,Destroy=2,Draw=3,Enabled=4,Context=5,Quiesce=6,Camera=7};
struct Command{CommandKind kind{};Ticket ticket{};u32 sourceId{};u64 context{};bool enabled{};CameraAnchor camera{};DrawPacket draw{};};
using Queue=SpscQueue<Command,QueueCapacity>;
static_assert(__is_trivially_copyable(Command),"V6 queue stores immutable value copies");
struct ProducerEntry{Ticket ticket{};u32 sourceId{};bool active{};};
struct ScopeEntry{GeometryLease lease{};u64 epoch{};bool overflow{};};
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
 bool pending_{};Command pendingCommand_{};bool exhausted_{},quiesced_{};CameraAnchor camera_{};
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
  else if(command.kind==CommandKind::Context){epoch_=command.context;camera_={};for(u32 i=0;i<MaxPrograms;i++)entries_[i]={};}
  else if(command.kind==CommandKind::Camera)camera_=command.camera;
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
 bool currentGeometry(GeometryLease&out)const noexcept{
  if(pending_||quiesced_||!depth_||overflowDepth_||scopePoisoned_||scopes_[depth_-1].epoch!=epoch_)return false;
  out=scopes_[depth_-1].lease;return true;
 }
 bool currentCamera(CameraAnchor&out)const noexcept{if(pending_||quiesced_||!camera_.serial)return false;out=camera_;return true;}
 Submit setCamera(const CameraAnchor&camera)noexcept{
  if(pending_)return Submit::DeferredControl;
  if(quiesced_||camera.context!=epoch_||!camera.frame||!camera.serial||camera.serial<=camera_.serial||camera.frame<camera_.frame||!within(camera.world,1048576.f))return Submit::Rejected;
  Command command{};command.kind=CommandKind::Camera;command.camera=camera;return control(command);
 }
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
  scopes_[depth_++]={{frame,entity,serial,role},epoch_,false};return GeometryScope(this,serial,false);
 }
 Submit draw(const Ticket&ticket,u64 drawId,const DrawSubmission&submission)noexcept{
  if(pending_||quiesced_||!camera_.serial)return Submit::RouteOriginal;
  if(ticket.slot>=MaxPrograms||!entries_[ticket.slot].active||!equal(entries_[ticket.slot].ticket,ticket))return Submit::RouteOriginal;
  Command command{};command.kind=CommandKind::Draw;command.draw.ticket=ticket;command.draw.drawId=drawId;command.draw.submission=submission;command.draw.camera=camera_;
  if(depth_&&!overflowDepth_&&!scopePoisoned_&&scopes_[depth_-1].epoch==epoch_)command.draw.geometry=scopes_[depth_-1].lease;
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
 void(*ownedDraw)(void*,const ProgramBinding&,const DrawPacket&,const RelativeSnapshot&,const RelativeUniformPacket&)noexcept{};
 void(*originalDraw)(void*,const Ticket&,u64 drawId)noexcept{};
};
struct ConsumerEntry{ProgramBinding binding{};bool live{},owned{};};
struct Statistics{u64 creates{},linked{},failedLinks{},duplicatePrograms{},retired{},ownedDraws{},zeroDraws{},originalDraws{},staleControls{},contextLosses{},cameraUpdates{},staleCameraDraws{},unsafeRangeDraws{};};
class Consumer{
 Queue&queue_;const SourcePolicy*policies_;u32 policyCount_;Sink sink_;
 Array<ConsumerEntry,MaxPrograms>entries_{};Array<u64,MaxPrograms>lastGeneration_{};u64 epoch_{1};bool enabled_{true},quiesced_{},processing_{};CameraAnchor camera_{};Statistics statistics_{};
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
  if(command.kind==CommandKind::Camera){
   const auto&c=command.camera;
   if(c.context!=epoch_||!c.frame||!c.serial||c.serial<=camera_.serial||c.frame<camera_.frame||!within(c.world,1048576.f)){++statistics_.staleControls;return;}
   camera_=c;++statistics_.cameraUpdates;return;
  }
  if(command.kind==CommandKind::Context){
   if(epoch_==~u64(0)||!command.context||command.context!=epoch_+1){++statistics_.staleControls;return;}
   for(u32 i=0;i<MaxPrograms;i++)retire(entries_[i],true);epoch_=command.context;camera_={};++statistics_.contextLosses;return;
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
  if(!equalCamera(draw.camera,camera_)){++statistics_.staleCameraDraws;original(draw);return;}
  InputSnapshot input=draw.submission.input;
  if(!enabled_||draw.geometry.role!=GeometryRole::World3D)input.validMask=input.dynamicMask=input.spotMask=0;
  const auto&submission=draw.submission;
  if(submission.range.drawId!=draw.drawId){++statistics_.unsafeRangeDraws;original(draw);return;}
  const RangeResult validated=validateRange(input,draw.geometry,draw.camera,submission.object,t,submission.range,submission.bounds,submission.raster,t.epoch,epoch_);
  if(!validated.accepted){++statistics_.unsafeRangeDraws;original(draw);return;}
  const RelativeSnapshot&snapshot=validated.snapshot;
  const RelativeUniformPacket&uniforms=validated.packet;
  ++statistics_.ownedDraws;if(!snapshot.lights.dynamicMask)++statistics_.zeroDraws;
  if(sink_.ownedDraw)sink_.ownedDraw(sink_.user,entry.binding,draw,snapshot,uniforms);
 }
public:
 // Must run on ONE context-owning consumer thread, including all link callbacks.
 // Nested callback pumps cannot consume a later lifecycle command mid-draw.
 void execute(const Command&command)noexcept{if(processing_)return;processing_=true;executeImpl(command);processing_=false;}
 bool processOne()noexcept{if(processing_)return false;Command command{};if(!queue_.pop(command))return false;execute(command);return true;}
};
}
