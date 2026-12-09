#include "relative_snapshot.h"
using namespace rrp::night;
using namespace rrp::night::lights;
using namespace rrp::night::lights::relative_v6;
extern "C" void* memset(void* p,int n,usize s){auto* b=static_cast<u8*>(p);for(usize i=0;i<s;i++)b[i]=u8(n);return p;}
extern "C" void* memcpy(void* d,const void* s,usize n){auto* a=static_cast<u8*>(d);const auto* b=static_cast<const u8*>(s);for(usize i=0;i<n;i++)a[i]=b[i];return d;}
extern "C" int _fltused=0;
extern "C" __declspec(dllexport) unsigned ProbeRelative(const float* matrix,const float* cameraValues,
 unsigned long long cameraSerial,unsigned fault,float* output){
 GeometryLease geometry{72,415,908,GeometryRole::World3D};
 InputSnapshot input{};input.frame=72;input.targetEntity=415;input.validMask=7;input.dynamicMask=7;input.spotMask=5;
 input.materialDiffuse={.9f,.8f,.7f};
 input.lights[0]={{1,2,3},{.25f,.5f,.75f},{0,0,-1},1.f,.9f,.7f,LightRole::Spot};
 input.lights[1]={{4,5,6},{.5f,.25f,.125f},{},2.f,0,0,LightRole::Point};
 input.lights[2]={{7,8,9},{.1f,.2f,.3f},{0,-1,0},3.f,.85f,.6f,LightRole::Spot};
 CameraAnchor camera{72,55,cameraSerial,{cameraValues[0],cameraValues[1],cameraValues[2]}};
 ObjectAnchor object{};object.frame=72;object.context=55;object.entity=415;object.geometrySerial=908;
 for(u32 i=0;i<16;i++)object.matrix[i]=matrix[i];
 u64 inputContext=55,consumerContext=55;
 switch(fault){
 case 1:camera.frame++;break;case 2:camera.context++;break;case 3:object.frame++;break;
 case 4:object.context++;break;case 5:object.entity++;break;case 6:object.geometrySerial++;break;
 case 7:geometry.serial=0;break;case 8:geometry.role=GeometryRole::Other;break;
 case 9:input.frame++;break;case 10:input.targetEntity++;break;case 11:inputContext++;break;
 case 12:consumerContext=0;break;case 13:input.dynamicMask=0;input.spotMask=0;break;
 case 14:input.spotMask=2.25;break;case 15:object.matrix[12]=.1f;break;
 case 16:object.matrix[15]=.9f;break;case 17:camera.world.x=1048577.f;break;
 }
 const auto value=canonicalizeRelative(input,geometry,camera,object,inputContext,consumerContext);
 const auto packet=relativeUniformPacket(value);
 for(u32 i=0;i<48;i++)output[i]=packet.values[i];
 return unsigned(value.lights.dynamicMask);
}
