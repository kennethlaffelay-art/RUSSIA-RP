#pragma once
#include "../mesh-bounds-v1/mesh_bounds.h"
// OFF numeric broadphase only. It never authenticates live renderer inputs.
namespace rrp::night::light_volume_cull_v1 {
namespace mesh=rrp::night::mesh_bounds_v1;using mesh::u8;using mesh::u32;using mesh::u64;
struct ObjectIdentity{u64 entity{},geometrySerial{},meshRevision{},transformSerial{};};
struct ErrorIdentity{u64 frame{},contextSerial{},programGeneration{},sourceContractID{},driverContractID{},cameraSerial{};};
struct Sphere{mesh::Vec3 center{};float radius{};};
struct Input{
 ObjectIdentity object{};ErrorIdentity error{};u64 lightSnapshotSerial{};u32 activeMask{};
 mesh::Result geometry{};float matrix[16]{};mesh::Vec3 camera{};Sphere lights[3]{};
};
// A producer must certify this implication for ALL possibly contributing
// shader/interpolator/helper samples: distance(ideal affine AABB,ideal center)
// <= ideal radius + slack. It covers camera-relative arithmetic, radius error,
// geometry interpolation and the named source/driver contract, not just CPU.
// Merely supplying this struct does NOT establish that implication.
struct ErrorEnvelope{
 u32 provided{};ObjectIdentity object{};ErrorIdentity error{};u64 lightSnapshotSerial{};u32 activeMask{};
 mesh::Digest meshSHA256{};float matrix[16]{};mesh::Vec3 camera{};Sphere lights[3]{};double worldDistanceSlack{};
};
enum class Status:u32{KeepAllUncertain=0,Qualified=1,NoActive=2,Quarantine=3};
enum class Reason:u32{MissingEnvelope=0,NumericProof=1,NoActive=2,InvalidMask=3,InvalidMesh=4,InvalidMatrix=5,InvalidCamera=6,InvalidSphere=7,IdentityMismatch=8,InvalidSlack=9,ArithmeticUncertain=10};
struct Interval{double low{},high{};};
struct Statistics{u32 active{},tested{},cleared{},kept{},touchOrOverlap{},lowerGapZero{};};
struct Result{u32 proposedMask{},clearedMask{};Status status{};Reason reason{};Statistics statistics{};Interval world[3]{};double distanceSquaredLower[3]{},radiusSquaredUpper[3]{};};
inline u32 bits(float v)noexcept{return __builtin_bit_cast(u32,v);}
inline u64 bits(double v)noexcept{return __builtin_bit_cast(u64,v);}
inline double number(u64 v)noexcept{return __builtin_bit_cast(double,v);}
inline bool finite(float v)noexcept{return(bits(v)&0x7f800000u)!=0x7f800000u;}
inline bool finite(double v)noexcept{return(bits(v)&0x7ff0000000000000ull)!=0x7ff0000000000000ull;}
// Exact binary32->binary64 by bits, including subnormals under DAZ/FTZ.
inline double exact(float v)noexcept{
 const u32 word=bits(v),exponent=(word>>23)&255,mantissa=word&0x7fffff;const u64 sign=u64(word>>31)<<63;
 if(!exponent){if(!mantissa)return number(sign);u32 top=0;for(u32 x=mantissa;x>>=1;)++top;return number(sign|(u64(top+874)<<52)|(u64(mantissa-(1u<<top))<<(52-top)));}
 return number(sign|(u64(exponent+896)<<52)|(u64(mantissa)<<29));
}
// Endpoints are rounded outward by one binary64 ULP. Tiny arithmetic results
// expand to +/-MIN_NORMAL, so endpoint DAZ/FTZ cannot invalidate enclosure.
// Operations use volatile binary64 stores and must compile without fast-math
// or contraction/reassociation. Any nonfinite result aborts the whole cull.
inline bool outward(double value,bool upper,double&out)noexcept{
 if(!finite(value))return false;u64 word=bits(value),magnitude=word&0x7fffffffffffffffull;
 if(magnitude<0x0010000000000000ull){out=number((upper?0ull:0x8000000000000000ull)|0x0010000000000000ull);return true;}
 if(upper)word=word>>63?word-1:word+1;else word=word>>63?word+1:word-1;out=number(word);return finite(out);
}
inline bool multiply(double a,double b,bool upper,double&out)noexcept{volatile double value=a*b;return outward(value,upper,out);}
inline bool sum(double a,double b,bool upper,double&out)noexcept{volatile double value=a+b;return outward(value,upper,out);}
inline bool subtract(double a,double b,bool upper,double&out)noexcept{volatile double value=a-b;return outward(value,upper,out);}
inline bool equal(const ObjectIdentity&a,const ObjectIdentity&b)noexcept{return a.entity==b.entity&&a.geometrySerial==b.geometrySerial&&a.meshRevision==b.meshRevision&&a.transformSerial==b.transformSerial;}
inline bool equal(const ErrorIdentity&a,const ErrorIdentity&b)noexcept{return a.frame==b.frame&&a.contextSerial==b.contextSerial&&a.programGeneration==b.programGeneration&&a.sourceContractID==b.sourceContractID&&a.driverContractID==b.driverContractID&&a.cameraSerial==b.cameraSerial;}
inline bool equal(const mesh::Digest&a,const mesh::Digest&b)noexcept{for(u32 j=0;j<32;j++)if(a.bytes[j]!=b.bytes[j])return false;return true;}
inline bool equal(mesh::Vec3 a,mesh::Vec3 b)noexcept{return bits(a.x)==bits(b.x)&&bits(a.y)==bits(b.y)&&bits(a.z)==bits(b.z);}
inline bool identified(const ObjectIdentity&v)noexcept{return v.entity&&v.geometrySerial&&v.meshRevision&&v.transformSerial;}
inline bool identified(const ErrorIdentity&v)noexcept{return v.frame&&v.contextSerial&&v.programGeneration&&v.sourceContractID&&v.driverContractID&&v.cameraSerial;}
inline bool finite(mesh::Vec3 v)noexcept{return finite(v.x)&&finite(v.y)&&finite(v.z);}
inline double component(mesh::Vec3 v,u32 c)noexcept{return exact(c==0?v.x:c==1?v.y:v.z);}
inline bool meshValid(const mesh::Result&m)noexcept{
 if(m.accepted!=1||!m.referencedCount||!finite(m.minimum)||!finite(m.maximum)||!finite(m.localAbs))return false;bool nonzero=false;for(u32 j=0;j<32;j++)nonzero|=m.semanticSHA256.bytes[j]!=0;if(!nonzero)return false;
 for(u32 c=0;c<3;c++){const double lo=component(m.minimum,c),hi=component(m.maximum,c),abs=component(m.localAbs,c);if(lo>hi||abs<0||abs<lo||abs< -lo||abs<hi||abs< -hi)return false;}return true;
}
inline bool affineWorld(const Input&input,Interval*out)noexcept{
 for(u32 row=0;row<3;row++){
  double lower=exact(input.matrix[row*4+3]),upper=lower;
  for(u32 col=0;col<3;col++){
   const double a=exact(input.matrix[row*4+col]),lo=component(input.geometry.minimum,col),hi=component(input.geometry.maximum,col);double l=0,h=0,nextL=0,nextH=0;
   if(!multiply(a,a<0?hi:lo,false,l)||!multiply(a,a<0?lo:hi,true,h)||!sum(lower,l,false,nextL)||!sum(upper,h,true,nextH))return false;lower=nextL;upper=nextH;
  }
  out[row]={lower,upper};
 }
 return true;
}
inline Result keep(const Input&input,Status status,Reason reason)noexcept{Result out{};out.proposedMask=input.activeMask;out.status=status;out.reason=reason;for(u32 j=0;j<3;j++)if(input.activeMask&(1u<<j)){++out.statistics.active;++out.statistics.kept;}return out;}
inline Result cull(const Input&input,const ErrorEnvelope&envelope)noexcept{
 if(input.activeMask&~7u)return keep(input,Status::Quarantine,Reason::InvalidMask);
 if(!meshValid(input.geometry))return keep(input,Status::Quarantine,Reason::InvalidMesh);
 for(u32 j=0;j<16;j++)if(!finite(input.matrix[j]))return keep(input,Status::Quarantine,Reason::InvalidMatrix);
 if((bits(input.matrix[12])&0x7fffffffu)||(bits(input.matrix[13])&0x7fffffffu)||(bits(input.matrix[14])&0x7fffffffu)||bits(input.matrix[15])!=0x3f800000u)return keep(input,Status::Quarantine,Reason::InvalidMatrix);
 if(!finite(input.camera))return keep(input,Status::Quarantine,Reason::InvalidCamera);
 for(u32 j=0;j<3;j++)if(input.activeMask&(1u<<j))if(!finite(input.lights[j].center)||!finite(input.lights[j].radius)||exact(input.lights[j].radius)<0)return keep(input,Status::Quarantine,Reason::InvalidSphere);
 if(!input.activeMask)return keep(input,Status::NoActive,Reason::NoActive);
 if(envelope.provided!=1)return keep(input,Status::KeepAllUncertain,Reason::MissingEnvelope);
 if(!identified(input.object)||!identified(input.error)||!input.lightSnapshotSerial||!equal(input.object,envelope.object)||!equal(input.error,envelope.error)||input.lightSnapshotSerial!=envelope.lightSnapshotSerial||input.activeMask!=envelope.activeMask||!equal(input.geometry.semanticSHA256,envelope.meshSHA256)||!equal(input.camera,envelope.camera))return keep(input,Status::KeepAllUncertain,Reason::IdentityMismatch);
 for(u32 j=0;j<16;j++)if(bits(input.matrix[j])!=bits(envelope.matrix[j]))return keep(input,Status::KeepAllUncertain,Reason::IdentityMismatch);
 for(u32 j=0;j<3;j++)if(input.activeMask&(1u<<j))if(!equal(input.lights[j].center,envelope.lights[j].center)||bits(input.lights[j].radius)!=bits(envelope.lights[j].radius))return keep(input,Status::KeepAllUncertain,Reason::IdentityMismatch);
 if(!finite(envelope.worldDistanceSlack)||((bits(envelope.worldDistanceSlack)>>63)&&(bits(envelope.worldDistanceSlack)&0x7fffffffffffffffull)))return keep(input,Status::KeepAllUncertain,Reason::InvalidSlack);
 Result out=keep(input,Status::Qualified,Reason::NumericProof);if(!affineWorld(input,out.world))return keep(input,Status::Quarantine,Reason::ArithmeticUncertain);
 double slack=envelope.worldDistanceSlack;const u64 slackMagnitude=bits(slack)&0x7fffffffffffffffull;if(slackMagnitude&&slackMagnitude<0x0010000000000000ull)slack=number(0x0010000000000000ull);
 for(u32 j=0;j<3;j++)if(input.activeMask&(1u<<j)){
  double lowerSquared=0;bool zeroGap=true;
  for(u32 axis=0;axis<3;axis++){
   const double center=component(input.lights[j].center,axis);double gap=0,term=0,next=0;
   if(center<out.world[axis].low){if(!subtract(out.world[axis].low,center,false,gap))return keep(input,Status::Quarantine,Reason::ArithmeticUncertain);}
   else if(center>out.world[axis].high){if(!subtract(center,out.world[axis].high,false,gap))return keep(input,Status::Quarantine,Reason::ArithmeticUncertain);}
   if(gap<0)gap=0;zeroGap&=gap==0;if(!multiply(gap,gap,false,term))return keep(input,Status::Quarantine,Reason::ArithmeticUncertain);if(term<0)term=0;if(!sum(lowerSquared,term,false,next))return keep(input,Status::Quarantine,Reason::ArithmeticUncertain);lowerSquared=next<0?0:next;
  }
  double radius=0,upperSquared=0;if(!sum(exact(input.lights[j].radius),slack,true,radius)||!multiply(radius,radius,true,upperSquared))return keep(input,Status::KeepAllUncertain,Reason::ArithmeticUncertain);
  ++out.statistics.tested;out.statistics.lowerGapZero+=zeroGap;out.distanceSquaredLower[j]=lowerSquared;out.radiusSquaredUpper[j]=upperSquared;
  if(lowerSquared>upperSquared){out.proposedMask&=~(1u<<j);out.clearedMask|=1u<<j;++out.statistics.cleared;--out.statistics.kept;}else ++out.statistics.touchOrOverlap;
 }
 return out;
}
}
