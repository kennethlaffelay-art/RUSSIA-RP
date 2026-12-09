// Test-only C bridge. Runtime API and source policy remain unchanged.
#include "test_driver.cpp"
struct CBuildResult{u32 program{},linked{},exclusive{},reserved{};u64 epoch{};u8 vertex[32]{},fragment[32]{};};
using CBuild=u32(*)(u32,u64,u64,u64,CBuildResult*);
using CRetire=void(*)(u32,u64,u32);
using COwned=void(*)(u32,u32,u64,u64,u64,u64,const float*,u32);
using COriginal=void(*)(u64,u64,u64,u64);
struct BridgeState{
 Queue queue{};Producer producer;Consumer consumer;
 CBuild buildCallback{};CRetire retireCallback{};COwned ownedCallback{};COriginal originalCallback{};
 BridgeState(CBuild build,CRetire retire,COwned owned,COriginal original)noexcept:
  producer(queue,QualifiedSources,QualifiedSourceCount),consumer(queue,QualifiedSources,QualifiedSourceCount,{this,onBuild,onRetire,onOwned,onOriginal}),buildCallback(build),retireCallback(retire),ownedCallback(owned),originalCallback(original){}
 static LinkProof onBuild(void*user,const Ticket&t,const SourcePolicy&source)noexcept{
  auto&s=*static_cast<BridgeState*>(user);CBuildResult answer{};LinkProof proof{};
  if(!s.buildCallback||!s.buildCallback(source.id,t.object,t.generation,t.epoch,&answer))return proof;
  proof.program=answer.program;proof.linked=answer.linked==1;proof.exclusive=answer.exclusive==1;proof.epoch=answer.epoch;
  for(u32 i=0;i<32;i++){proof.actualCandidate.vertex.bytes[i]=answer.vertex[i];proof.actualCandidate.fragment.bytes[i]=answer.fragment[i];}return proof;
 }
 static void onRetire(void*user,const ProgramBinding&b,bool lost)noexcept{auto&s=*static_cast<BridgeState*>(user);if(s.retireCallback)s.retireCallback(b.program,b.ticket.epoch,lost?1:0);}
 static void onOwned(void*user,const ProgramBinding&b,u64 id,const Snapshot&,const UniformPacket&packet)noexcept{auto&s=*static_cast<BridgeState*>(user);if(s.ownedCallback)s.ownedCallback(b.program,b.sourceId,b.ticket.object,b.ticket.generation,b.ticket.epoch,id,packet.values.values,42);}
 static void onOriginal(void*user,const Ticket&t,u64 id)noexcept{auto&s=*static_cast<BridgeState*>(user);if(s.originalCallback)s.originalCallback(t.object,t.generation,t.epoch,id);}
};
alignas(BridgeState)static u8 bridgeStorage[sizeof(BridgeState)]{};static BridgeState*bridge{};
EXPORT u32 BridgeReset(CBuild build,CRetire retire,COwned owned,COriginal original){if(!build||!retire||!owned||!original)return 0;bridge=new(bridgeStorage)BridgeState(build,retire,owned,original);return 1;}
EXPORT u32 BridgeCreate(u64 object,u32 sourceId){if(!bridge||sourceId<1||sourceId>QualifiedSourceCount)return u32(Submit::Rejected);return u32(bridge->producer.create(object,QualifiedSources[sourceId-1].candidate));}
EXPORT u32 BridgeDestroy(u64 object){if(!bridge)return u32(Submit::Rejected);Ticket t{};if(!bridge->producer.ticket(object,t))return u32(Submit::Rejected);return u32(bridge->producer.destroy(t));}
EXPORT u32 BridgeDraw(u64 object,u64 drawId,u32 role,u64 frame,u64 entity,const InputSnapshot*input){
 if(!bridge||!input)return u32(Submit::RouteOriginal);Ticket t{};if(!bridge->producer.ticket(object,t))return u32(Submit::RouteOriginal);
 auto scope=bridge->producer.scope(role==1?GeometryRole::World3D:GeometryRole::Other,entity,frame);return u32(bridge->producer.draw(t,drawId,*input));
}
EXPORT u32 BridgeDrawRawTicket(u64 object,u64 generation,u64 epoch,u32 slot,u64 drawId,const InputSnapshot*input){
 if(!bridge||!input)return 0;Command command{};command.kind=CommandKind::Draw;command.draw.ticket={object,generation,epoch,slot};command.draw.drawId=drawId;command.draw.geometry={input->frame,input->targetEntity,999,GeometryRole::World3D};command.draw.input=*input;return bridge->queue.push(command)?1:0;
}
EXPORT u32 BridgeTicket(u64 object,u64*result){if(!bridge||!result)return 0;Ticket t{};if(!bridge->producer.ticket(object,t))return 0;result[0]=t.object;result[1]=t.generation;result[2]=t.epoch;result[3]=t.slot;return 1;}
EXPORT u32 BridgeEnabled(u32 enabled){return bridge?u32(bridge->producer.enabled(enabled==1)):u32(Submit::Rejected);}
EXPORT u32 BridgeContext(){return bridge?u32(bridge->producer.contextLoss()):u32(Submit::Rejected);}
EXPORT u32 BridgeQuiesce(){return bridge?u32(bridge->producer.requestDetach()):u32(Submit::Rejected);}
EXPORT u32 BridgeProcess(){return bridge&&bridge->consumer.processOne()?1:0;}
EXPORT u32 BridgeCanDetach(){return bridge&&bridge->consumer.canDetach()?1:0;}
EXPORT u64 BridgeSizeInput(){return sizeof(InputSnapshot);}EXPORT u64 BridgeSizeBuild(){return sizeof(CBuildResult);}
EXPORT u64 BridgeStats(u32 field){if(!bridge)return 0;const auto&s=bridge->consumer.statistics();switch(field){case 0:return s.creates;case 1:return s.linked;case 2:return s.failedLinks;case 3:return s.duplicatePrograms;case 4:return s.retired;case 5:return s.ownedDraws;case 6:return s.zeroDraws;case 7:return s.originalDraws;case 8:return s.staleControls;case 9:return s.contextLosses;default:return 0;}}
