#include "relative_snapshot.h"
#if defined(_WIN32)
#define RRP_EXPORT extern "C" __declspec(dllexport)
#else
#define RRP_EXPORT extern "C" __attribute__((visibility("default")))
#endif
using namespace rrp::night;using namespace rrp::night::lights;using namespace rrp::night::lights::relative_v6;
extern "C" void*memset(void*p,int value,usize size){auto*b=static_cast<u8*>(p);for(usize i=0;i<size;i++)b[i]=u8(value);return p;}
extern "C" void*memcpy(void*out,const void*input,usize size){auto*a=static_cast<u8*>(out);const auto*b=static_cast<const u8*>(input);for(usize i=0;i<size;i++)a[i]=b[i];return out;}
#if defined(_WIN32)
extern "C" int _fltused=0;
#endif
static u64 checks=0,failures=0,first=0;
static void check(bool v)noexcept{++checks;if(!v){++failures;if(!first)first=checks;}}
static bool same(float a,float b)noexcept{return __builtin_bit_cast(u32,a)==__builtin_bit_cast(u32,b);}
static bool zero(const RelativeUniformPacket&p)noexcept{for(u32 i=0;i<48;i++)if(!same(p.values[i],0.f))return false;return true;}
RRP_EXPORT u64 RunRelativeSnapshotTests()noexcept {
 checks=failures=first=0;GeometryLease geometry{51,94,773,GeometryRole::World3D};InputSnapshot input{};input.frame=51;input.targetEntity=94;input.materialDiffuse={.8f,.7f,.6f};CameraAnchor camera{51,8,105,{-32768.f,16384.f,3.f}};ObjectAnchor object{};object.frame=51;object.context=8;object.entity=94;object.geometrySerial=773;object.matrix[0]=object.matrix[5]=object.matrix[10]=object.matrix[15]=1.f;object.matrix[3]=-32768.f;object.matrix[7]=16384.f;
 for(u32 mask=0;mask<8;mask++)for(u32 spot=0;spot<8;spot++){
  if(spot&~mask)continue;input.validMask=7;input.dynamicMask=mask;input.spotMask=spot;
  for(u32 i=0;i<3;i++){input.lights[i]={{-32768.f+.25f*float(i),16384.f,.45f},{.4f,.7f,.9f},{0,0,-1},1.3f,.9982f,.998f,(spot&(1u<<i))?LightRole::Spot:LightRole::Point};}
  const auto base=canonicalize(input,geometry);const auto original=uniformPacket(base);const auto snapshot=canonicalizeRelative(input,geometry,camera,object,8,8);const auto packet=relativeUniformPacket(snapshot);
  for(u32 i=0;i<42;i++)check(same(packet.values[i],original.values[i]));
  for(u32 i=0;i<48;i++)check(finite(packet.values[i]));
  if(!mask)check(zero(packet));else{check(same(packet.values[42],-32768.f)&&same(packet.values[43],16384.f)&&same(packet.values[44],3.f));check(same(packet.values[45],0.f)&&same(packet.values[46],0.f)&&same(packet.values[47],-3.f));}
 }
 // Actual layout is a gap-free 48-lane cover; first 12 objects exactly preserve V4.
 u32 cursor=0;for(u32 i=0;i<14;i++){check(RelativeUniformLayouts[i].offset==cursor);cursor+=RelativeUniformLayouts[i].components;if(i<12){check(RelativeUniformLayouts[i].offset==UniformLayouts[i].offset);check(RelativeUniformLayouts[i].components==UniformLayouts[i].components);for(u32 c=0;;c++){check(RelativeUniformLayouts[i].name[c]==UniformLayouts[i].name[c]);if(!UniformLayouts[i].name[c])break;}}}check(cursor==48);
 input.dynamicMask=1;input.spotMask=1;input.lights[0].role=LightRole::Spot;
 for(u32 fault=0;fault<27;fault++){
  auto g=geometry;auto in=input;auto ca=camera;auto ob=object;u64 ic=8,cc=8;
  switch(fault){case 0:ca.frame++;break;case 1:ob.frame++;break;case 2:in.frame++;break;case 3:ca.context++;break;case 4:ob.context++;break;case 5:ic++;break;case 6:cc=0;break;case 7:ca.serial=0;break;case 8:ob.entity++;break;case 9:ob.geometrySerial++;break;case 10:g.serial=0;break;case 11:g.role=GeometryRole::Other;break;case 12:in.targetEntity++;break;case 13:ca.world.x=__builtin_bit_cast(float,u32(0x7f800000));break;case 14:ca.world.y=__builtin_bit_cast(float,u32(0x7fc00000));break;case 15:ob.matrix[4]=__builtin_bit_cast(float,u32(0xff800000));break;case 16:ob.matrix[3]=__builtin_bit_cast(float,u32(0x7fc00000));break;case 17:ob.matrix[12]=.001f;break;case 18:ob.matrix[13]=-.001f;break;case 19:ob.matrix[14]=1.f;break;case 20:ob.matrix[15]=.999f;break;case 21:ca.world.x=1048577.f;break;case 22:ob.matrix[3]=-1048577.f;break;case 23:in.spotMask=2.25;break;case 24:in.validMask=0;break;case 25:in.lights[0].axis={};break;case 26:in.lights[0].rgb={};break;}
  const auto p=relativeUniformPacket(canonicalizeRelative(in,g,ca,ob,ic,cc));check(zero(p));
 }
 // Distinct anchors use double subtraction of exact uploaded floats, including
 // signed zero and adjacent representable large/small finite coordinates.
 const Vec3 origins[]={{32768.f,-16384.f,0.f},{-32768.f,16384.f,0.f},{.125f,-.0625f,1.25f},{1048576.f,-1048576.f,4096.f}};
 for(u32 i=0;i<4;i++){auto ob=object;ob.matrix[3]=origins[i].x;ob.matrix[7]=origins[i].y;ob.matrix[11]=origins[i].z;auto ca=camera;ca.world={origins[i].x+.25f,origins[i].y-.5f,origins[i].z+3.f};if(!within(ca.world,1048576.f))continue;const auto ss=canonicalizeRelative(input,geometry,ca,ob,8,8);check(ss.lights.dynamicMask==1);check(same(ss.objectOriginRelative.x,float(double(ob.matrix[3])-double(ca.world.x))));check(same(ss.objectOriginRelative.y,float(double(ob.matrix[7])-double(ca.world.y))));check(same(ss.objectOriginRelative.z,float(double(ob.matrix[11])-double(ca.world.z))));}
 // Fresh valid packet followed by invalid input must not retain anchors/light.
 check(!zero(relativeUniformPacket(canonicalizeRelative(input,geometry,camera,object,8,8))));camera.frame++;check(zero(relativeUniformPacket(canonicalizeRelative(input,geometry,camera,object,8,8))));
 return failures;
}
RRP_EXPORT u64 GetRelativeChecks()noexcept{return checks;}
RRP_EXPORT u64 GetRelativeFirstFailure()noexcept{return first;}
