"""Derive a separate V6 lifecycle core from immutable V4; never edit V4."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
P=R.parent/'light-transport/light_transport.h'
PIN='dcb64ea67356974ecefa2555a3da69130e88b609c6ef52ca00f3d32a0eb02fd6'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();assert sha(raw)==PIN
 original=raw.decode();body=original[original.index('struct ProducerEntry'):]
 def replace(old,new):
  nonlocal body
  assert body.count(old)==1,old
  body=body.replace(old,new)
 replace('struct ScopeEntry{GeometryLease lease{};bool overflow{};};','struct ScopeEntry{GeometryLease lease{};u64 epoch{};bool overflow{};};')
 replace('bool pending_{};Command pendingCommand_{};bool exhausted_{},quiesced_{};', 'bool pending_{};Command pendingCommand_{};bool exhausted_{},quiesced_{};CameraAnchor camera_{};')
 replace('else if(command.kind==CommandKind::Context){epoch_=command.context;for(u32 i=0;i<MaxPrograms;i++)entries_[i]={};}', 'else if(command.kind==CommandKind::Context){epoch_=command.context;camera_={};for(u32 i=0;i<MaxPrograms;i++)entries_[i]={};}\n  else if(command.kind==CommandKind::Camera)camera_=command.camera;')
 replace('u64 epoch()const noexcept{return epoch_;}\n bool ticket', '''u64 epoch()const noexcept{return epoch_;}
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
 bool ticket''')
 replace('scopes_[depth_++]={{frame,entity,serial,role},false};','scopes_[depth_++]={{frame,entity,serial,role},epoch_,false};')
 replace('Submit draw(const Ticket&ticket,u64 drawId,const InputSnapshot&input)noexcept{','Submit draw(const Ticket&ticket,u64 drawId,const DrawSubmission&submission)noexcept{')
 replace('if(pending_||quiesced_)return Submit::RouteOriginal;','if(pending_||quiesced_||!camera_.serial)return Submit::RouteOriginal;')
 replace('command.draw.input=input;','command.draw.submission=submission;command.draw.camera=camera_;')
 replace('if(depth_&&!overflowDepth_&&!scopePoisoned_)command.draw.geometry=scopes_[depth_-1].lease;','if(depth_&&!overflowDepth_&&!scopePoisoned_&&scopes_[depth_-1].epoch==epoch_)command.draw.geometry=scopes_[depth_-1].lease;')
 replace('void(*ownedDraw)(void*,const ProgramBinding&,u64 drawId,const Snapshot&,const UniformPacket&)noexcept{};','void(*ownedDraw)(void*,const ProgramBinding&,const DrawPacket&,const RelativeSnapshot&,const RelativeUniformPacket&)noexcept{};')
 replace('u64 creates{},linked{},failedLinks{},duplicatePrograms{},retired{},ownedDraws{},zeroDraws{},originalDraws{},staleControls{},contextLosses{};','u64 creates{},linked{},failedLinks{},duplicatePrograms{},retired{},ownedDraws{},zeroDraws{},originalDraws{},staleControls{},contextLosses{},cameraUpdates{},staleCameraDraws{},unsafeRangeDraws{};')
 replace('bool enabled_{true},quiesced_{},processing_{};Statistics statistics_{};','bool enabled_{true},quiesced_{},processing_{};CameraAnchor camera_{};Statistics statistics_{};')
 replace('if(command.kind==CommandKind::Context){\n   if(epoch_', '''if(command.kind==CommandKind::Camera){
   const auto&c=command.camera;
   if(c.context!=epoch_||!c.frame||!c.serial||c.serial<=camera_.serial||c.frame<camera_.frame||!within(c.world,1048576.f)){++statistics_.staleControls;return;}
   camera_=c;++statistics_.cameraUpdates;return;
  }
  if(command.kind==CommandKind::Context){
   if(epoch_''')
 replace('epoch_=command.context;++statistics_.contextLosses;return;','epoch_=command.context;camera_={};++statistics_.contextLosses;return;')
 replace('const Snapshot snapshot=enabled_?canonicalize(draw.input,draw.geometry):Snapshot{};\n  const UniformPacket uniforms=uniformPacket(snapshot);\n  ++statistics_.ownedDraws;if(!snapshot.dynamicMask)++statistics_.zeroDraws;\n  if(sink_.ownedDraw)sink_.ownedDraw(sink_.user,entry.binding,draw.drawId,snapshot,uniforms);', '''if(!equalCamera(draw.camera,camera_)){++statistics_.staleCameraDraws;original(draw);return;}
  InputSnapshot input=draw.submission.input;
  if(!enabled_||draw.geometry.role!=GeometryRole::World3D)input.validMask=input.dynamicMask=input.spotMask=0;
  const auto&submission=draw.submission;
  if(submission.range.drawId!=draw.drawId){++statistics_.unsafeRangeDraws;original(draw);return;}
  const RangeResult validated=validateRange(input,draw.geometry,draw.camera,submission.object,t,submission.range,submission.bounds,submission.raster,t.epoch,epoch_);
  if(!validated.accepted){++statistics_.unsafeRangeDraws;original(draw);return;}
  const RelativeSnapshot&snapshot=validated.snapshot;
  const RelativeUniformPacket&uniforms=validated.packet;
  ++statistics_.ownedDraws;if(!snapshot.lights.dynamicMask)++statistics_.zeroDraws;
  if(sink_.ownedDraw)sink_.ownedDraw(sink_.user,entry.binding,draw,snapshot,uniforms);''')
 top='''#pragma once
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
'''
 p=R/'light_transport_v6.h';assert not p.exists();p.write_text(top+body)
 provenance={'schema':'rrp-v6-lifecycle-derivation-v1','upstream':{'path':P.relative_to(W).as_posix(),'sha256':PIN,'bytes':len(raw)},'newCoreSHA256':sha(p.read_bytes()),'generatorSHA256':sha(Path(__file__).read_bytes()),'runtimeEnabled':False,'actualGame':False,'delta':['Separate v6_transport namespace/DrawSubmission/48-lane callback ABI; no V4 class or policy changes.','FIFO Camera control and copied draw camera checked against consumer-owned current camera; generation/frame/context/serial validation.','Exact object matrix, mesh/raster range ownership certificates copied into each draw; rejected range routes original before V6 sink callback.','Source qualification, lifecycle tombstones, queue release/acquire, one pending control, reentrant pump exclusion and quiescence retained from V4.','Scope captures context epoch; old scopes cannot authorize a new-context geometry draw.'],'callerObligations':['Pending first control retained; additional DeferredControl intents are not stored and caller must retry.','Consumer detach acknowledgment does not join the producer or end callback/scope lifetimes.','Range certificates are trusted producer obligations, not proof of actual renderer capture.'],'frozenV4Modified':False}
 q=R/'core-derivation.json';assert not q.exists();q.write_text(json.dumps(provenance,indent=2)+'\n');print(json.dumps({'coreSHA256':sha(p.read_bytes()),'provenanceSHA256':sha(q.read_bytes())}))
if __name__=='__main__':main()
