#pragma once
// NEW isolated backend: immutable V7 policy + frozen151fe core + fresh3d4f cache.
#include "../light-transport-v6/light_transport_v6.h"
#include "../uniform-cache-v1/uniform_cache.h"
namespace rrp::night::lights::v7_backend {
namespace core=v6_transport;namespace uploads=uniform_cache_v1;
struct BuildResult{core::LinkProof proof{};Array<uploads::i32,14>locations{};};
struct Hooks{
 void*user{};
 BuildResult(*build)(void*,const Ticket&,const SourcePolicy&)noexcept{};
 void(*retire)(void*,const core::ProgramBinding&,bool contextLost)noexcept{};
 bool(*bind)(void*,const core::ProgramBinding&)noexcept{};
 bool(*write)(void*,const core::ProgramBinding&,uploads::i32,const UniformLayout&,const float*)noexcept{};
 void(*draw)(void*,const core::ProgramBinding&,const core::DrawPacket&,const relative_v6::RelativeSnapshot&,const relative_v6::RelativeUniformPacket&)noexcept{};
 void(*original)(void*,const Ticket&,u64 drawId)noexcept{};
};
struct Locations{core::ProgramBinding binding{};Array<uploads::i32,14>values{};bool present{};};
inline bool sameBinding(const core::ProgramBinding&a,const core::ProgramBinding&b)noexcept{return equal(a.ticket,b.ticket)&&a.sourceId==b.sourceId&&a.program==b.program;}
struct Statistics{u64 ownedAttempts{},candidateDraws{},coreOriginalRoutes{},cacheOriginalRoutes{},bindFailures{},missingLocationRoutes{},zeroWriteDraws{},uniformWrites{};};
template<u32 CacheCapacity=64>class Backend{
 Hooks hooks_;core::Queue queue_{};core::Producer producer_;uploads::Cache<CacheCapacity>cache_{};
 core::Consumer consumer_;Array<Locations,MaxPrograms>locations_{};core::ProgramBinding writing_{};
 bool processing_{};Statistics statistics_{};uploads::Result lastResult_{};
 void original(const Ticket&t,u64 id,bool fromCache)noexcept{
  if(fromCache)++statistics_.cacheOriginalRoutes;else ++statistics_.coreOriginalRoutes;
  if(hooks_.original)hooks_.original(hooks_.user,t,id);
 }
 static core::LinkProof build(void*user,const Ticket&t,const SourcePolicy&policy)noexcept{
  auto&s=*static_cast<Backend*>(user);if(!s.configured()||t.slot>=MaxPrograms)return {};
  auto answer=s.hooks_.build(s.hooks_.user,t,policy);
  const core::ProgramBinding binding{t,policy.id,answer.proof.program};
  uploads::Key key{binding,t.epoch,answer.locations};
  if(!uploads::validKey(key)){answer.proof.linked=false;s.locations_[t.slot]={};}
  else s.locations_[t.slot]={binding,answer.locations,true};
  // This is a private location snapshot, not an ownership grant. The frozen
  // consumer still checks actual source/context/exclusivity/duplicate handles.
  return answer.proof;
 }
 static void retire(void*user,const core::ProgramBinding&binding,bool lost)noexcept{
  auto&s=*static_cast<Backend*>(user);s.cache_.forgetProgram(binding.ticket.epoch,binding.program);
  if(binding.ticket.slot<MaxPrograms&&sameBinding(s.locations_[binding.ticket.slot].binding,binding))s.locations_[binding.ticket.slot]={};
  if(s.hooks_.retire)s.hooks_.retire(s.hooks_.user,binding,lost);
 }
 static bool write(void*user,u32 program,uploads::i32 location,const UniformLayout&layout,const float*values)noexcept{
  auto&s=*static_cast<Backend*>(user);if(program!=s.writing_.program||!s.hooks_.write)return false;
  return s.hooks_.write(s.hooks_.user,s.writing_,location,layout,values);
 }
 static void owned(void*user,const core::ProgramBinding&binding,const core::DrawPacket&draw,const relative_v6::RelativeSnapshot&snapshot,const relative_v6::RelativeUniformPacket&packet)noexcept{
  auto&s=*static_cast<Backend*>(user);++s.statistics_.ownedAttempts;
  if(binding.ticket.slot>=MaxPrograms||!s.locations_[binding.ticket.slot].present||!sameBinding(s.locations_[binding.ticket.slot].binding,binding)){
   ++s.statistics_.missingLocationRoutes;s.cache_.invalidateProgram(binding.ticket.epoch,binding.program);s.original(binding.ticket,draw.drawId,true);return;
  }
  // Mandatory even on a zero-write cache hit: Write cannot own GL binding.
  if(!s.hooks_.bind(s.hooks_.user,binding)){
   ++s.statistics_.bindFailures;s.cache_.invalidateProgram(binding.ticket.epoch,binding.program);s.original(binding.ticket,draw.drawId,true);return;
  }
  const uploads::Key key{binding,binding.ticket.epoch,s.locations_[binding.ticket.slot].values};
  s.writing_=binding;s.lastResult_=s.cache_.apply(key,packet,write,&s);s.writing_={};
  s.statistics_.uniformWrites+=s.lastResult_.writes;
  if(!s.lastResult_.drawReady()){s.original(binding.ticket,draw.drawId,true);return;}
  if(!s.lastResult_.writes)++s.statistics_.zeroWriteDraws;
  ++s.statistics_.candidateDraws;s.hooks_.draw(s.hooks_.user,binding,draw,snapshot,packet);
 }
 static void original(void*user,const Ticket&t,u64 id)noexcept{static_cast<Backend*>(user)->original(t,id,false);}
public:
 Backend(const SourcePolicy*policies,u32 count,Hooks hooks)noexcept:hooks_(hooks),producer_(queue_,policies,count),consumer_(queue_,policies,count,{this,build,retire,owned,original}){}
 Backend(const Backend&)=delete;Backend&operator=(const Backend&)=delete;
 bool configured()const noexcept{return consumer_.configured()&&hooks_.build&&hooks_.retire&&hooks_.bind&&hooks_.write&&hooks_.draw&&hooks_.original;}
 // Producer methods/scopes run on ONE producer. Never expose the queue or the
 // consumer's tables to it. Owner must join producer before destroying Backend.
 core::Producer&producer()noexcept{return producer_;}
 bool processOne()noexcept{if(processing_)return false;processing_=true;const bool result=consumer_.processOne();processing_=false;return result;}
 bool canDetach()const noexcept{return consumer_.canDetach();}
 const core::Statistics&coreStatistics()const noexcept{return consumer_.statistics();}
 const uploads::Statistics&cacheStatistics()const noexcept{return cache_.statistics();}
 const Statistics&statistics()const noexcept{return statistics_;}
 const uploads::Result&lastUpload()const noexcept{return lastResult_;}
 // Owner-context methods, including synchronous invalidation inside Write.
 void invalidateAll()noexcept{cache_.invalidateAll();}
 void invalidateProgram(u64 context,u32 program)noexcept{cache_.invalidateProgram(context,program);}
};
}
