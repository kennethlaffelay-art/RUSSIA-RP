#include "uniform_cache.h"
using namespace rrp::night;namespace b=rrp::night::lights;namespace c=b::uniform_cache_v1;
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
struct Writer{
 c::Cache<4>*cache{};Array<c::Packet,128>gpu{};u32 calls{},failAt{},actionAt{},action{},bad{};c::Result inner{};
 c::Key nestedKey{};c::Packet nestedPacket{};c::Key*mutateKey{};c::Packet*mutatePacket{};
 static bool write(void*user,u32 program,c::i32 location,const b::UniformLayout&layout,const float*values)noexcept{
  auto&s=*static_cast<Writer*>(user);++s.calls;if(program>=128||location<0){++s.bad;return false;}
  for(u32 n=0;n<layout.components;n++){if(!b::finite(values[n]))++s.bad;s.gpu[program].values[layout.offset+n]=values[n];}
  if(s.calls==s.actionAt){
   if(s.action==1)s.cache->invalidateProgram(s.nestedKey.context,s.nestedKey.binding.program);
   if(s.action==2)s.cache->invalidateAll();
   if(s.action==3)s.inner=s.cache->apply(s.nestedKey,s.nestedPacket,write,&s);
   if(s.action==4){s.mutateKey->locations[0]=-1;s.mutatePacket->values[47]=900.f;}
  }
  return s.calls!=s.failAt;
 }
 void mode(u32 failure=0,u32 actionKind=0,u32 when=0)noexcept{calls=0;failAt=failure;action=actionKind;actionAt=when;inner={};}
};
struct State{c::Cache<4>cache{};Writer writer{};State()noexcept{writer.cache=&cache;}};
alignas(State)static u8 storage[sizeof(State)]{};static State*state{};
static u64 checks{},failures{},firstFailure{};
static void check(bool v)noexcept{++checks;if(!v){++failures;if(!firstFailure)firstFailure=checks;}}
static void reset()noexcept{state=new(storage)State();}
static bool same(const c::Packet&a,const c::Packet&z)noexcept{for(u32 i=0;i<48;i++)if(__builtin_bit_cast(u32,a.values[i])!=__builtin_bit_cast(u32,z.values[i]))return false;return true;}
static c::Key key(u32 program=10,u64 generation=1,u64 context=1)noexcept{c::Key k{};k.binding={{1000+program,generation,context,program%64},1,program};k.context=context;for(u32 i=0;i<14;i++)k.locations[i]=100+c::i32(i);return k;}
static c::Packet packet()noexcept{
 b::InputSnapshot i{};i.frame=10;i.targetEntity=20;i.validMask=i.dynamicMask=i.spotMask=7;i.materialDiffuse={.8f,.7f,.6f};for(u32 n=0;n<3;n++){auto&l=i.lights[n];l.position={float(n),float(n+1),3};l.rgb={.8f,.7f,.6f};l.axis={.2f,.3f,-1};l.radius=20;l.cosInner=.95f;l.cosOuter=.7f;l.role=b::LightRole::Spot;}
 const b::GeometryLease g{10,20,1,b::GeometryRole::World3D};const b::relative_v6::CameraAnchor camera{10,1,1,{1,2,3}};b::relative_v6::ObjectAnchor object{10,1,20,1,{}};object.matrix[0]=object.matrix[5]=object.matrix[10]=object.matrix[15]=1;object.matrix[3]=5;object.matrix[7]=7;object.matrix[11]=9;return b::relative_v6::relativeUniformPacket(b::relative_v6::canonicalizeRelative(i,g,camera,object,1,1));
}
static c::Result apply(const c::Key&k,const c::Packet&p)noexcept{return state->cache.apply(k,p,Writer::write,&state->writer);}
static void fresh(const c::Key&k,const c::Packet&p)noexcept{state->writer.mode();auto r=apply(k,p);check(r.drawReady()&&r.writes==14&&state->writer.calls==14);check(same(state->writer.gpu[k.binding.program],p));}
EXPORT u32 RunDeterministic(){
 checks=failures=firstFailure=0;reset();auto k=key();auto p=packet();check(c::finitePacket(p)&&c::validKey(k));fresh(k,p);state->writer.mode();auto r=apply(k,p);check(r.status==c::Status::Cached&&r.drawReady()&&r.committed&&r.writes==0&&state->writer.calls==0);
 p.values[45]+=.25f;state->writer.mode();r=apply(k,p);check(r.writes==1&&state->writer.calls==1&&r.committed&&same(state->writer.gpu[10],p));p.values[42]+=.25f;state->writer.mode();r=apply(k,p);check(r.writes==1&&same(state->writer.gpu[10],p));
 // One changed component updates its whole logical object and no others.
 for(u32 n=0;n<14;n++){const auto&layout=b::relative_v6::RelativeUniformLayouts[n];p.values[layout.offset]+=.01f;state->writer.mode();r=apply(k,p);check(r.drawReady()&&r.writes==1&&same(state->writer.gpu[10],p));}
 // Explicit +0/-0 comparison is bitwise, never arithmetic equality.
 p.values[45]=0.f;state->writer.mode();r=apply(k,p);check(r.writes==1);p.values[45]=__builtin_bit_cast(float,u32(0x80000000));state->writer.mode();r=apply(k,p);check(r.writes==1&&__builtin_bit_cast(u32,state->writer.gpu[10].values[45])==0x80000000);state->writer.mode();check(apply(k,p).writes==0);p.values[45]=0;state->writer.mode();check(apply(k,p).writes==1);
 // Finite validation runs over every lane before any write, even on a hit.
 const u32 exceptional[]={0x7fc00000,0x7f800000,0xff800000};for(u32 n=0;n<48;n++)for(u32 bits:exceptional){auto invalid=p;invalid.values[n]=__builtin_bit_cast(float,bits);state->writer.mode();r=apply(k,invalid);check(r.status==c::Status::RejectedPacket&&!r.drawReady()&&r.writes==0&&state->writer.calls==0);}
 state->writer.mode();check(apply(k,p).writes==0);
 for(u32 n=0;n<9;n++){auto bad=k;switch(n){case 0:bad.binding.ticket.object=0;break;case 1:bad.binding.ticket.generation=0;break;case 2:bad.binding.ticket.epoch=0;break;case 3:bad.binding.ticket.slot=64;break;case 4:bad.binding.sourceId=0;break;case 5:bad.binding.program=0;break;case 6:++bad.context;break;case 7:bad.locations[0]=-1;break;case 8:bad.locations[0]=bad.locations[1];break;}state->writer.mode();r=apply(bad,p);check(r.status==c::Status::RejectedKey&&!r.drawReady()&&state->writer.calls==0);}
 r=state->cache.apply(k,p,nullptr,nullptr);check(r.status==c::Status::RejectedKey&&!r.drawReady());
 // Every owner-generation/source/location/context invalidation forces full14.
 for(u32 n=0;n<7;n++){reset();auto changed=key();auto v=packet();fresh(changed,v);switch(n){case 0:++changed.binding.ticket.object;break;case 1:++changed.binding.ticket.generation;break;case 2:++changed.binding.sourceId;break;case 3:++changed.binding.ticket.slot;break;case 4:for(u32 q=0;q<14;q++)changed.locations[q]+=1000;break;case 5:++changed.context;++changed.binding.ticket.epoch;break;case 6:++changed.binding.program;break;}fresh(changed,v);}
 reset();k=key();p=packet();fresh(k,p);state->cache.invalidateProgram(k.context,10);fresh(k,p);state->cache.invalidateAll();fresh(k,p);state->cache.forgetProgram(k.context,10);fresh(k,p);
 // A reused actual handle cannot leave an older key as a valid cached alias.
 auto newer=k;++newer.binding.ticket.generation;fresh(newer,p);fresh(k,p);check(state->cache.statistics().aliasReplacements>=2);
 // Every partial write failure makes the whole entry cold, including fail14.
 for(u32 fail=1;fail<=14;fail++){reset();k=key();p=packet();state->writer.mode(fail);r=apply(k,p);check(r.status==c::Status::FailedWrite&&!r.drawReady()&&!r.committed&&r.writes==fail);fresh(k,p);state->writer.mode();check(apply(k,p).writes==0);}
 // Invalidations during writes abort before a candidate may draw or commit.
 for(u32 action=1;action<=3;action++){reset();k=key();p=packet();state->writer.nestedKey=k;state->writer.nestedPacket=p;state->writer.mode(0,action,3);r=apply(k,p);check(r.status==c::Status::Interrupted&&!r.drawReady()&&!r.committed&&r.writes==3);if(action==3)check(state->writer.inner.status==c::Status::RefusedReentrant&&!state->writer.inner.drawReady());fresh(k,p);}
 // Callback mutation cannot alter the copied key or packet halfway through it.
 reset();k=key();p=packet();const auto staged=p;state->writer.mutateKey=&k;state->writer.mutatePacket=&p;state->writer.mode(0,4,1);r=apply(k,p);check(r.drawReady()&&r.writes==14&&same(state->writer.gpu[10],staged));k=key();p=staged;state->writer.mode();check(apply(k,p).writes==0);
 // Full capacity must upload uncached, preserve every existing live entry/draw.
 reset();p=packet();for(u32 n=0;n<4;n++)fresh(key(10+n),p);k=key(30);state->writer.mode();r=apply(k,p);check(r.status==c::Status::UncachedCapacity&&r.drawReady()&&!r.committed&&r.writes==14&&same(state->writer.gpu[30],p));state->writer.mode();check(apply(k,p).writes==14);state->writer.mode();check(apply(key(10),p).writes==0);state->cache.forgetProgram(1,11);fresh(k,p);state->writer.mode();check(apply(k,p).writes==0);
 // Repeated finite camera/object/light changes keep all48 GPU-model lanes exact.
 for(u32 n=0;n<2000;n++){p.values[45]=float(n%97)*.01f;p.values[14]=float(n%31);state->writer.mode();r=apply(k,p);check(r.drawReady()&&r.writes<=2&&same(state->writer.gpu[30],p));}
 check(state->writer.bad==0);return failures?1:0;
}
EXPORT u64 GetChecks(){return checks;}EXPORT u64 GetFailures(){return failures;}EXPORT u64 GetFirstFailure(){return firstFailure;}
EXPORT u64 GetSizeState(){return sizeof(State);}EXPORT u64 GetSizeCommand(){return sizeof(c::Key);}EXPORT u64 GetSizeCache(){return sizeof(c::Cache<64>);}
