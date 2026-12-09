#include "range_snapshot.h"
using namespace rrp::night;using namespace rrp::night::lights;using namespace rrp::night::lights::relative_v6;using namespace rrp::night::lights::relative_v6::range_v1;
#define EXPORT extern "C" __declspec(dllexport)
extern "C" void*memset(void*p,int value,usize size){auto*b=static_cast<u8*>(p);for(usize i=0;i<size;i++)b[i]=u8(value);return p;}
extern "C" void*memcpy(void*out,const void*input,usize size){auto*a=static_cast<u8*>(out);const auto*b=static_cast<const u8*>(input);for(usize i=0;i<size;i++)a[i]=b[i];return out;}
extern "C" int _fltused=0;
struct Fixture {
 InputSnapshot input{};GeometryLease geometry{77,94,773,GeometryRole::World3D};CameraAnchor camera{77,8,105,{-32768,16384,3}};ObjectAnchor object{};Ticket current{201,17,8,0};DrawRangeLease draw{};GeometryBounds mesh{};RasterEnvelope raster{};
 Fixture()noexcept{
  input.frame=77;input.targetEntity=94;input.validMask=7;input.dynamicMask=7;input.spotMask=2;input.materialDiffuse={.8f,.7f,.6f};for(u32 i=0;i<3;i++)input.lights[i]={{-32768.f+.25f*float(i),16384,.45f},{.4f,.7f,.9f},{0,0,-1},1.3f,.95f,.7f,i==1?LightRole::Spot:LightRole::Point};
  object.frame=77;object.context=8;object.entity=94;object.geometrySerial=773;object.matrix[0]=object.matrix[5]=object.matrix[10]=object.matrix[15]=1;object.matrix[3]=-32768;object.matrix[7]=16384;
  Digest digest{};digest.bytes[0]=47;digest.bytes[31]=119;draw={current,900,105,44,9,digest};mesh={94,773,44,digest,{1,1,1}};raster={current,77,900,773,105,44,9,digest,1.5,1,1,1,17,1};
 }
 RangeResult evaluate(u64 ic=8,u64 cc=8)const noexcept{return validateRange(input,geometry,camera,object,current,draw,mesh,raster,ic,cc);}
};
static u64 checks=0,failures=0,first=0;
static void check(bool v)noexcept{++checks;if(!v){++failures;if(!first)first=checks;}}
static bool same(float a,float b)noexcept{return __builtin_bit_cast(u32,a)==__builtin_bit_cast(u32,b);}
static bool zero(const RelativeUniformPacket&p)noexcept{for(float v:p.values.values)if(!same(v,0.f))return false;return true;}
static float next(float x)noexcept{return __builtin_bit_cast(float,__builtin_bit_cast(u32,x)+1);}
EXPORT u64 RunRangeDeterministic()noexcept{
 checks=failures=first=0;Fixture baseline{};const auto initial=baseline.evaluate();check(initial.accepted&&initial.lightingActive&&!zero(initial.packet));
 for(u32 dyn=0;dyn<8;dyn++)for(u32 spots=0;spots<8;spots++)if(!(spots&~dyn)){
  Fixture f{};f.input.dynamicMask=dyn;f.input.spotMask=spots;for(u32 i=0;i<3;i++)f.input.lights[i].role=spots&(1u<<i)?LightRole::Spot:LightRole::Point;const auto r=f.evaluate();check(r.accepted);const auto old=uniformPacket(canonicalize(f.input,f.geometry));for(u32 i=0;i<42;i++)check(same(r.packet.values[i],old.values[i]));check(r.lightingActive==(dyn!=0));if(!dyn)check(zero(r.packet));
 }
 // Genuine finite-input counterexample: the old adapter accepts FLT_MAX basis,
 // but its unconditional new vertex product with local Position.x=2 overflows.
 Fixture huge{};huge.object.matrix[0]=__builtin_bit_cast(float,u32(0x7f7fffff));const auto old=canonicalizeRelative(huge.input,huge.geometry,huge.camera,huge.object,8,8);check(old.lights.dynamicMask!=0);volatile float a=huge.object.matrix[0],b=2.f;const float product=a*b;check(!finite(product));const auto rejected=huge.evaluate();check(!rejected.accepted&&zero(rejected.packet));
 huge.input.dynamicMask=huge.input.spotMask=0;check(!huge.evaluate().accepted&&zero(huge.evaluate().packet));huge.geometry.role=GeometryRole::Other;check(!huge.evaluate().accepted&&zero(huge.evaluate().packet));
 for(u32 fault=0;fault<68;fault++){
  Fixture f{};u64 ic=8,cc=8;
  switch(fault){
   case 0:f.current.object=0;break;case 1:f.current.generation=0;break;case 2:f.current.epoch=0;break;case 3:f.current.slot=64;break;case 4:f.draw.ticket.generation++;break;case 5:f.draw.drawId=0;break;case 6:f.draw.cameraSerial=0;break;case 7:f.draw.meshRevision=0;break;case 8:f.draw.materialRevision=0;break;case 9:f.draw.meshDigest={};break;case 10:f.geometry.frame=0;break;case 11:f.geometry.entity=0;break;case 12:f.geometry.serial=0;break;case 13:f.input.frame++;break;case 14:f.input.targetEntity++;break;case 15:f.camera.frame++;break;case 16:f.camera.context++;break;case 17:f.camera.serial++;break;case 18:f.object.frame++;break;case 19:f.object.context++;break;case 20:f.object.entity++;break;case 21:f.object.geometrySerial++;break;case 22:ic++;break;case 23:cc++;break;
   case 24:f.mesh.entity++;break;case 25:f.mesh.geometrySerial++;break;case 26:f.mesh.meshRevision++;break;case 27:f.mesh.meshDigest.bytes[0]^=1;break;case 28:f.mesh.localAbs.x=-1;break;case 29:f.mesh.localAbs.x=next(4096.f);break;case 30:f.mesh.localAbs.y=__builtin_bit_cast(float,u32(0x7fc00000));break;case 31:f.object.matrix[0]=next(64.f);break;case 32:f.object.matrix[5]=-next(64.f);break;case 33:f.object.matrix[12]=.001f;break;case 34:f.object.matrix[15]=.999f;break;case 35:f.object.matrix[3]=next(1048576.f);break;case 36:f.camera.world.x=next(1048576.f);break;case 37:f.object.matrix[9]=__builtin_bit_cast(float,u32(0x7f800000));break;
   case 38:f.raster.ticket.generation++;break;case 39:f.raster.frame++;break;case 40:f.raster.drawId++;break;case 41:f.raster.geometrySerial++;break;case 42:f.raster.cameraSerial++;break;case 43:f.raster.meshRevision++;break;case 44:f.raster.materialRevision++;break;case 45:f.raster.meshDigest.bytes[31]^=1;break;case 46:f.raster.screenBarycentricL1=.999;break;case 47:f.raster.screenBarycentricL1=4.1;break;case 48:f.raster.clipWMinimum=0;break;case 49:f.raster.clipWMinimum=0x1p-9;break;case 50:f.raster.clipWMaximum=0x1p17;break;case 51:f.raster.clipWMaximum=.5;break;case 52:f.raster.perspectiveDenominatorAbsMinimum=0;break;case 53:f.raster.perspectiveDenominatorAbsMinimum=0x1p-17;break;case 54:f.raster.vertexBaseAbs=0x1p17;break;case 55:f.raster.vertexOutColorAbs=1.001;break;case 56:f.raster.perspectiveDenominatorAbsMinimum=.1;break;case 57:f.raster.vertexBaseAbs=0x1p16;break;
   case 58:f.input.lights[0].position.x=next(1048576.f);break;case 59:f.input.lights[0].radius=next(4096.f);break;case 60:f.input.lights[0].radius=1.e-4f;break;case 61:f.input.lights[0].rgb.x=next(16.f);break;case 62:f.input.lights[1].axis={};break;case 63:f.input.lights[1].cosInner=.70001f;break;case 64:f.input.spotMask=2.25;break;case 65:f.input.validMask=0;break;case 66:f.input.lights[0].role=LightRole::Spot;break;case 67:f.input.materialDiffuse.x=4.01f;break;
  }
  const auto r=f.evaluate(ic,cc);check(!r.accepted&&zero(r.packet)&&!r.lightingActive);
 }
 // Endpoints and tiny/degenerate geometry are finite admissions, not clamps.
 const float coefficients[]={-64.f,0.f,64.f,0x1p-100f};for(float coefficient:coefficients){Fixture f{};f.object.matrix[0]=coefficient;const auto r=f.evaluate();check(r.accepted);check(f.object.matrix[0]==coefficient);}
 {Fixture f{};f.mesh.localAbs={4096,4096,4096};const auto r=f.evaluate();check(r.accepted);}
 {Fixture f{};f.geometry.role=GeometryRole::Other;f.input.spotMask=2.25;const auto r=f.evaluate();check(r.accepted&&!r.lightingActive&&zero(r.packet));}
 {Fixture f{};f.input.dynamicMask=f.input.spotMask=0;const auto r=f.evaluate();check(r.accepted&&!r.lightingActive&&zero(r.packet));}
 // An honest admission API cannot inspect external vertex memory. This forged
 // local bound is deliberately accepted, demonstrating the missing trusted
 // certificate generator instead of claiming validation of actual geometry.
 {Fixture forged{};const auto r=forged.evaluate();volatile float unreportedLocal=0x1p120f;check(r.accepted&&unreportedLocal>forged.mesh.localAbs.x);}
 return failures;
}
EXPORT u64 GetRangeChecks()noexcept{return checks;}EXPORT u64 GetRangeFirstFailure()noexcept{return first;}
EXPORT u32 EvaluateRange(const float*matrix,const float*local,const double*certificate,const float*camera,const float*positions,const float*radii,u32 dynamic,u32 spots,u32 role,float*packet,double*proof)noexcept{
 Fixture f{};for(u32 i=0;i<16;i++)f.object.matrix[i]=matrix[i];f.mesh.localAbs={local[0],local[1],local[2]};f.camera.world={camera[0],camera[1],camera[2]};f.raster.screenBarycentricL1=certificate[0];f.raster.clipWMinimum=certificate[1];f.raster.clipWMaximum=certificate[2];f.raster.perspectiveDenominatorAbsMinimum=certificate[3];f.raster.vertexBaseAbs=certificate[4];f.raster.vertexOutColorAbs=certificate[5];f.input.dynamicMask=dynamic;f.input.spotMask=spots;f.geometry.role=role==1?GeometryRole::World3D:GeometryRole::Other;for(u32 i=0;i<3;i++){f.input.lights[i].position={positions[i*3],positions[i*3+1],positions[i*3+2]};f.input.lights[i].radius=radii[i];f.input.lights[i].role=spots&(1u<<i)?LightRole::Spot:LightRole::Point;}
 const auto result=f.evaluate();for(u32 i=0;i<48;i++)packet[i]=result.packet.values[i];proof[0]=result.bounds.effectiveWeightL1;proof[1]=result.bounds.fragmentWorldAbs;proof[2]=result.bounds.fragmentRelativeAbs;proof[3]=result.bounds.fragmentBaseAbs;for(u32 i=0;i<3;i++){proof[4+i]=result.bounds.vertexWorldAbs[i];proof[7+i]=result.bounds.vertexRelativeAbs[i];}proof[10]=result.bounds.maxSurfaceToLight;proof[11]=result.bounds.maxDistanceSquared;proof[12]=result.bounds.maxDerivativeCross;proof[13]=result.bounds.maxRawNormalSquared;proof[14]=result.bounds.maxLightDelta;
 if(result.accepted){const auto canonical=uniformPacket(canonicalize(f.input,f.geometry));for(u32 i=0;i<42;i++)if(!same(result.packet.values[i],canonical.values[i]))return 0xffffffffu;}
 return (result.accepted?1u:0u)|(result.lightingActive?2u:0u)|(u32(result.reason)<<8);
}
