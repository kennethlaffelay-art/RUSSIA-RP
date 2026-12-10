#pragma once
// Separate OFFLAB optimization. One private context-owning thread only.
// Every external mutation/relink/location/context change MUST invalidate it.
#include "../light-transport-v6/light_transport_v6.h"
namespace rrp::night::lights::uniform_cache_v1 {
using i32=__INT32_TYPE__;
using Packet=relative_v6::RelativeUniformPacket;
constexpr u32 Objects=14,Lanes=48;
struct Key{v6_transport::ProgramBinding binding{};u64 context{};Array<i32,Objects>locations{};};
inline bool equalKey(const Key&a,const Key&b)noexcept{
 if(!equal(a.binding.ticket,b.binding.ticket)||a.binding.sourceId!=b.binding.sourceId||a.binding.program!=b.binding.program||a.context!=b.context)return false;
 for(u32 i=0;i<Objects;i++)if(a.locations[i]!=b.locations[i])return false;return true;
}
inline bool validKey(const Key&k)noexcept{
 const auto&t=k.binding.ticket;if(!t.object||!t.generation||!t.epoch||t.slot>=MaxPrograms||!k.binding.sourceId||!k.binding.program||k.context!=t.epoch)return false;
 for(u32 i=0;i<Objects;i++){if(k.locations[i]<0)return false;for(u32 j=0;j<i;j++)if(k.locations[i]==k.locations[j])return false;}return true;
}
inline bool finitePacket(const Packet&p)noexcept{for(u32 i=0;i<Lanes;i++)if(!finite(p.values[i]))return false;return true;}
enum class Status:u32{Cached=0,UncachedCapacity=1,FailedWrite=2,Interrupted=3,RejectedPacket=4,RejectedKey=5,RefusedReentrant=6};
// drawReady reports uniform residency only, never actual GL binding/range/owner.
struct Result{Status status{Status::RejectedKey};u32 writes{};bool committed{};bool drawReady()const noexcept{return status==Status::Cached||status==Status::UncachedCapacity;}};
using Write=bool(*)(void*,u32 program,i32 location,const UniformLayout&,const float*)noexcept;
struct Statistics{u64 calls{},hits{},commits{},uncached{},writes{},writeFailures{},interrupted{},badPackets{},badKeys{},reentrant{},invalidations{},aliasReplacements{};};
struct Entry{Key key{};Packet packet{};bool occupied{},valid{};};
template<u32 Capacity=64>class Cache{
 static_assert(Capacity>0&&Capacity<=64,"Bounded private program cache");
 Array<Entry,Capacity>entries_{};Statistics statistics_{};u64 mutation_{};bool applying_{},interrupted_{},serialExhausted_{};
 void changed()noexcept{++statistics_.invalidations;if(applying_)interrupted_=true;if(mutation_==~u64(0))serialExhausted_=true;else ++mutation_;}
 Result finish(Result result)noexcept{applying_=false;return result;}
public:
 Cache()noexcept=default;Cache(const Cache&)=delete;Cache&operator=(const Cache&)=delete;
 const Statistics&statistics()const noexcept{return statistics_;}
 // Calls are legal only on the context owner. Cross-thread invalidation must be
 // marshalled/ordered by that owner, never made against this non-atomic table.
 void invalidateAll()noexcept{changed();for(u32 i=0;i<Capacity;i++)entries_[i]={};}
 void invalidateProgram(u64 context,u32 program)noexcept{changed();for(u32 i=0;i<Capacity;i++)if(entries_[i].occupied&&entries_[i].key.context==context&&entries_[i].key.binding.program==program)entries_[i].valid=false;}
 void forgetProgram(u64 context,u32 program)noexcept{changed();for(u32 i=0;i<Capacity;i++)if(entries_[i].occupied&&entries_[i].key.context==context&&entries_[i].key.binding.program==program)entries_[i]={};}
 // Owner MUST bind the intended GL program before apply/draw. A cache hit calls
 // Write zero times, so binding cannot be delegated exclusively to Write.
 Result apply(const Key&key,const Packet&packet,Write write,void*user)noexcept{
  ++statistics_.calls;
  if(applying_){++statistics_.reentrant;invalidateAll();return {Status::RefusedReentrant,0,false};}
  const Key stagedKey=key;const Packet staged=packet;
  if(!write||!validKey(stagedKey)){++statistics_.badKeys;return {Status::RejectedKey,0,false};}
  if(!finitePacket(staged)){++statistics_.badPackets;return {Status::RejectedPacket,0,false};}
  Entry*entry=nullptr;Entry*free=nullptr;
  for(u32 i=0;i<Capacity;i++){
   auto&e=entries_[i];
   if(e.occupied&&equalKey(e.key,stagedKey)){entry=&e;continue;}
   // A GLuint reused by a new generation/source/location table cannot retain
   // an old valid alias. Ticket admissibility itself remains the V6 core's job.
   if(e.occupied&&e.key.context==stagedKey.context&&e.key.binding.program==stagedKey.binding.program){e={};++statistics_.aliasReplacements;}
   if(!e.occupied&&!free)free=&e;
  }
  if(!entry&&!serialExhausted_){entry=free;if(entry){entry->key=stagedKey;entry->occupied=true;entry->valid=false;}}
  if(serialExhausted_)entry=nullptr;
  Array<bool,Objects>dirty{};u32 count=0;
  for(u32 i=0;i<Objects;i++){
   bool differs=!entry||!entry->valid;const auto&layout=relative_v6::RelativeUniformLayouts[i];
   if(!differs)for(u32 n=0;n<layout.components;n++)if(__builtin_bit_cast(u32,entry->packet.values[layout.offset+n])!=__builtin_bit_cast(u32,staged.values[layout.offset+n])){differs=true;break;}
   dirty[i]=differs;if(differs)++count;
  }
  if(!count){++statistics_.hits;return {Status::Cached,0,true};}
  if(entry)entry->valid=false;applying_=true;interrupted_=false;const u64 token=mutation_;u32 writes=0;
  for(u32 i=0;i<Objects;i++)if(dirty[i]){
   const auto&layout=relative_v6::RelativeUniformLayouts[i];++writes;++statistics_.writes;
   if(!write(user,stagedKey.binding.program,stagedKey.locations[i],layout,staged.values.values+layout.offset)){
    ++statistics_.writeFailures;if(entry)entry->valid=false;changed();return finish({Status::FailedWrite,writes,false});
   }
   if(interrupted_||mutation_!=token){++statistics_.interrupted;if(entry)entry->valid=false;return finish({Status::Interrupted,writes,false});}
  }
  if(entry&&entry->occupied&&equalKey(entry->key,stagedKey)&&!serialExhausted_){entry->packet=staged;entry->valid=true;++statistics_.commits;return finish({Status::Cached,writes,true});}
  ++statistics_.uncached;return finish({Status::UncachedCapacity,writes,false});
 }
};
static_assert(sizeof(Packet)==Lanes*sizeof(float),"No42-lane reinterpretation");
}
