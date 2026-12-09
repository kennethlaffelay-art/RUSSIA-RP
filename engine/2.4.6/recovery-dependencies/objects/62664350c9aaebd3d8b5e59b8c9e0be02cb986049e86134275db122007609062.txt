// Isolated selector CPU comparison. No EGL, JNI, Game or production library.
#include "shared/material_transform.h"
#include "inputs.h"
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>
using rrp::materials::Candidate;
namespace rrp::materials {
#define DECL(n) bool n(const std::string&,const std::string&,unsigned,Candidate&,const char*&)
DECL(BaselineMatte);DECL(BaselinePrelit);DECL(BaselineCar);
DECL(Phase2Matte);DECL(Phase2Prelit);DECL(Phase2Car);
#undef DECL
namespace phase2_matte_detail {bool rawKnown(const std::string&,const std::string&);}
namespace phase2_prelit_detail {bool rawKnown(const std::string&,const std::string&);}
namespace phase2_car_detail {bool rawKnown(const std::string&,const std::string&);}
}
using Fn=bool(*)(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
using Clock=std::chrono::steady_clock;
extern "C" unsigned Phase2MatteNecessaryKnownPairs();extern "C" unsigned Phase2PrelitNecessaryKnownPairs();extern "C" unsigned Phase2CarNecessaryKnownPairs();
static bool countAlloc=false;static uint64_t allocs=0,bytes=0;
extern "C" void* __real_malloc(size_t);
extern "C" void* __wrap_malloc(size_t n){if(countAlloc){++allocs;bytes+=n;}return __real_malloc(n);}
static unsigned checks=0,cases=0;static std::vector<std::string> failures;static volatile uint64_t sink=0;
static void check(bool v,const std::string& s){++checks;if(!v)failures.push_back(s);}
struct Result{Candidate out;std::string reason;bool ready;uint64_t ns,allocations,requestedBytes;};
static Result run(Fn fn,const std::string& v,const std::string& f,unsigned budget){Candidate out;out.vertex="UNCHANGED_VERTEX";out.fragment="UNCHANGED_FRAGMENT";out.varyingVectors=113;const char* reason=nullptr;allocs=bytes=0;countAlloc=true;const auto start=Clock::now();const bool ready=fn(v,f,budget,out,reason);const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();countAlloc=false;return {std::move(out),reason?reason:"",ready,static_cast<uint64_t>(ns),allocs,bytes};}
static Fn select(const char* family,bool optimized){using namespace rrp::materials;if(!std::strcmp(family,"matte"))return optimized?Phase2Matte:BaselineMatte;if(!std::strcmp(family,"prelit"))return optimized?Phase2Prelit:BaselinePrelit;return optimized?Phase2Car:BaselineCar;}
static bool rawKnown(const Input& i,const std::string& v,const std::string& f){using namespace rrp::materials;if(!std::strcmp(i.family,"matte"))return phase2_matte_detail::rawKnown(v,f);if(!std::strcmp(i.family,"prelit"))return phase2_prelit_detail::rawKnown(v,f);return phase2_car_detail::rawKnown(v,f);}
static bool unchanged(const Result& r){return !r.ready&&r.out.vertex=="UNCHANGED_VERTEX"&&r.out.fragment=="UNCHANGED_FRAGMENT"&&r.out.varyingVectors==113;}
static void compare(const Input& i,const std::string& name,const std::string& v,const std::string& f,unsigned budget,int expected=-1){auto a=run(select(i.family,false),v,f,budget),b=run(select(i.family,true),v,f,budget);++cases;check(a.ready==b.ready,name+" decision");check(a.reason==b.reason,name+" reason");check(a.out.vertex==b.out.vertex&&a.out.fragment==b.out.fragment&&a.out.varyingVectors==b.out.varyingVectors,name+" output exact");check(a.ready||(unchanged(a)&&unchanged(b)),name+" rejection immutable");if(expected>=0)check(a.ready==bool(expected),name+" expected original result");}
static void measurement(const char* name,const Result& a,const Result& b){std::cout<<"{\"name\":\""<<name<<"\",\"baselineNS\":"<<a.ns<<",\"phase2NS\":"<<b.ns<<",\"baselineAllocs\":"<<a.allocations<<",\"phase2Allocs\":"<<b.allocations<<",\"baselineRequestedBytes\":"<<a.requestedBytes<<",\"phase2RequestedBytes\":"<<b.requestedBytes<<"}";}
static bool chain(bool optimized,const std::string& v,const std::string& f,Candidate& out,const char*& reason){using namespace rrp::materials;return (optimized?Phase2Matte:BaselineMatte)(v,f,8,out,reason)||(optimized?Phase2Prelit:BaselinePrelit)(v,f,8,out,reason)||(optimized?Phase2Car:BaselineCar)(v,f,8,out,reason);}
static bool oldChain(const std::string& v,const std::string& f,unsigned,Candidate& out,const char*& reason){return chain(false,v,f,out,reason);}
static bool fastChain(const std::string& v,const std::string& f,unsigned,Candidate& out,const char*& reason){return chain(true,v,f,out,reason);}
static std::pair<uint64_t,uint64_t> batch(bool optimized){uint64_t n=0,a=0;for(unsigned r=0;r<3;r++)for(const auto& i:inputs){auto x=run(select(i.family,optimized),i.vertex,i.fragment,8);n+=x.ns;a+=x.allocations;sink+=x.out.vertex.size();}return {n,a};}
int main(int argc,char** argv){
 if(argc==3&&!std::strcmp(argv[1],"--cold-chain")){
  const Input* chosen=nullptr;for(const auto& i:inputs)if(!std::strcmp(i.family,argv[2])){chosen=&i;break;}
  std::string v=chosen?chosen->vertex:"#version 100\nvoid main(){gl_Position=vec4(0.);}",f=chosen?chosen->fragment:"#version 100\nprecision mediump float;void main(){gl_FragColor=vec4(1.);}";
  auto a=run(oldChain,v,f,8),b=run(fastChain,v,f,8);check(a.ready==b.ready&&a.reason==b.reason&&a.out.vertex==b.out.vertex&&a.out.fragment==b.out.fragment&&a.out.varyingVectors==b.out.varyingVectors,"chain equivalence");
  std::cout<<"{\"schema\":\"rrp-selector-phase2-cold-chain\",\"passed\":"<<(failures.empty()?"true":"false")<<",\"chainFamily\":\""<<argv[2]<<"\",\"measurement\":";measurement(argv[2],a,b);std::cout<<",\"CPUOnly\":true,\"GameOrFPS\":false}\n";return failures.empty()?0:1;
 }
 check(argc==1,"known arguments only");std::vector<Result> coldA,coldB;std::vector<std::string> coldNames;
 for(const char* family:{"matte","prelit","car"})for(const auto& i:inputs)if(!std::strcmp(i.family,family)){coldNames.push_back(family);coldA.push_back(run(select(family,false),i.vertex,i.fragment,8));coldB.push_back(run(select(family,true),i.vertex,i.fragment,8));break;}
 const unsigned necessaryCounts[]={Phase2MatteNecessaryKnownPairs(),Phase2PrelitNecessaryKnownPairs(),Phase2CarNecessaryKnownPairs()};for(unsigned n:necessaryCounts)check(n>0,"necessary predicates accept every known source");
 unsigned positives=0,rawHits=0,commentFallback=0,whiteFallback=0;
 for(const auto& i:inputs){std::string v=i.vertex,f=i.fragment;const std::string name=std::string(i.family)+i.flags+"q"+std::to_string(i.quality);rawHits+=rawKnown(i,v,f);compare(i,name+" raw",v,f,8,1);++positives;
  std::string wv=v+" \t\n",wf=f+"\n \t";check(!rawKnown(i,wv,wf),"whitespace uses original known token path");++whiteFallback;compare(i,name+" whitespace",wv,wf,8,1);
  std::string cv=v+"\n/* selector fallback */\n",cf=f+"\n// selector fallback\n";check(!rawKnown(i,cv,cf),"comments use original known token path");++commentFallback;compare(i,name+" comment",cv,cf,8,1);
  compare(i,name+" budget",v,f,0,0);compare(i,name+" duplicate",v+v,f,8,0);compare(i,name+" unknown",v+"\nfloat qaUnknown;\n",f,8,0);compare(i,name+" unterminated",v+"/*",f,8,0);compare(i,name+" NUL",v+std::string(1,'\0'),f,8,0);compare(i,name+" quoted",v+"\"bad\"",f,8,0);
  auto changed=v;const auto pos=changed.find("DirLightDirection");check(pos!=std::string::npos,"native primary direction exists");changed.replace(pos,17,"DirLightUnknown");compare(i,name+" semantic mutation",changed,f,8,0);
  auto ready=run(select(i.family,false),v,f,8);compare(i,name+" owned reentry",ready.out.vertex,ready.out.fragment,8,0);
 }
 for(const auto& i:inputs)if(i.quality==0){compare(i,std::string(i.family)+" oversized",std::string(65537,' '),i.fragment,8,0);break;}
 check(positives==216&&rawHits==216,"all216 exact captured native inputs hit raw lookup");check(commentFallback==216&&whiteFallback==216,"all432 variants use fallback");
 std::vector<std::pair<uint64_t,uint64_t>> a,b;for(unsigned k=0;k<5;k++){if(k%2){b.push_back(batch(true));a.push_back(batch(false));}else{a.push_back(batch(false));b.push_back(batch(true));}}
 std::cout<<"{\"schema\":\"rrp-selector-phase2-CPU-equivalence\",\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"comparisonCases\":"<<cases<<",\"necessaryKnownPairCounts\":["<<necessaryCounts[0]<<','<<necessaryCounts[1]<<','<<necessaryCounts[2]<<"],\"nativePositiveRows\":"<<positives<<",\"rawExactHits\":"<<rawHits<<",\"whitespaceFallbackCases\":"<<whiteFallback<<",\"commentFallbackCases\":"<<commentFallback<<",\"coldDirect\":[";
 for(unsigned i=0;i<coldA.size();i++){if(i)std::cout<<',';measurement(coldNames[i].c_str(),coldA[i],coldB[i]);}
 std::cout<<"],\"warmBatchSelectorCalls\":648,\"warmBatches\":[";for(unsigned i=0;i<a.size();i++){if(i)std::cout<<',';std::cout<<"{\"baselineNS\":"<<a[i].first<<",\"phase2NS\":"<<b[i].first<<",\"baselineAllocs\":"<<a[i].second<<",\"phase2Allocs\":"<<b[i].second<<"}";}
 std::cout<<"],\"CPUOnly\":true,\"GameOrFPS\":false,\"failures\":[";for(size_t i=0;i<failures.size();i++){if(i)std::cout<<',';std::cout<<'"'<<failures[i]<<'"';}std::cout<<"]}\n";return failures.empty()?0:1;
}
