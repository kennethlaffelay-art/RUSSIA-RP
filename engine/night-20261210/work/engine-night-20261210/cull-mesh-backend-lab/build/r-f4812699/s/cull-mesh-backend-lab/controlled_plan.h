#pragma once
// CPU-model contract ONLY. Never emits a production-driver/GPU envelope.
#include "../mesh-backend-lab/prepared_mesh.h"
#include "../mesh-backend-lab/mesh_fixtures.h"
#include "../light-transport-v7/qualified_sources_v7.h"
#include "../light-volume-cull-v1/light_volume_cull.h"
namespace rrp::night::controlled_cull_lab {
namespace b=rrp::night::lights;namespace c=rrp::night::light_volume_cull_v1;namespace m=rrp::night::mesh_bounds_v1;namespace mesh=rrp::night::mesh_backend_lab;
enum class Domain:u32{UnknownOrGPU=0,CPUBinary32NearestHelperL1Two=1};
constexpr u64 CPUModelID=0x4350554633320001ull;
constexpr u64 sourceID(u32 source)noexcept{return 0x5637000000000000ull|source;}
struct Authority{b::Ticket ticket{};b::GeometryLease geometry{};b::relative_v6::CameraAnchor camera{};u64 transformSerial{},lightSnapshotSerial{};u32 source{};b::SourceIdentity candidate{};};
struct Plan{c::Input numeric{};c::ErrorEnvelope envelope{};c::Result result{};b::InputSnapshot snapshot{};bool quarantine{};};
inline bool fixedMatrixCamera(const c::Input&x)noexcept{
 if(!((x.camera.x==0.f&&x.camera.y==0.f)||(x.camera.x==-32768.f&&x.camera.y==16384.f))||x.camera.z!=3.f)return false;
 for(u32 row=0;row<4;row++)for(u32 col=0;col<4;col++)if(col!=3&&c::bits(x.matrix[row*4+col])!=c::bits(row==col?1.f:0.f))return false;
 if(x.matrix[7]!=x.camera.y||x.matrix[11]!=0.f||x.matrix[15]!=1.f)return false;
 return x.matrix[3]==x.camera.x||x.matrix[3]==x.camera.x+.125f;
}
inline bool sameGeometry(const m::Result&a,const m::Result&b)noexcept{
 if(a.accepted!=b.accepted||a.referencedCount!=b.referencedCount||a.reserved!=b.reserved||!c::equal(a.semanticSHA256,b.semanticSHA256))return false;
 const float av[]{a.minimum.x,a.minimum.y,a.minimum.z,a.maximum.x,a.maximum.y,a.maximum.z,a.localAbs.x,a.localAbs.y,a.localAbs.z};
 const float bv[]{b.minimum.x,b.minimum.y,b.minimum.z,b.maximum.x,b.maximum.y,b.maximum.z,b.localAbs.x,b.localAbs.y,b.localAbs.z};for(u32 i=0;i<9;i++)if(c::bits(av[i])!=c::bits(bv[i]))return false;return true;
}
inline bool coherent(const c::Input&x,const mesh::PreparedMesh&p,const Authority&a)noexcept{
 return a.ticket.object&&a.ticket.generation&&a.ticket.epoch&&a.geometry.frame&&a.geometry.entity&&a.geometry.serial&&a.camera.serial&&a.geometry.frame==a.camera.frame&&a.camera.context==a.ticket.epoch&&x.object.entity==a.geometry.entity&&x.object.geometrySerial==a.geometry.serial&&x.object.meshRevision==p.revision()&&x.object.transformSerial==a.transformSerial&&x.error.frame==a.geometry.frame&&x.error.contextSerial==a.ticket.epoch&&x.error.programGeneration==a.ticket.generation&&x.error.cameraSerial==a.camera.serial&&x.lightSnapshotSerial==a.lightSnapshotSerial&&c::bits(x.camera.x)==c::bits(a.camera.world.x)&&c::bits(x.camera.y)==c::bits(a.camera.world.y)&&c::bits(x.camera.z)==c::bits(a.camera.world.z);
}
inline c::ErrorEnvelope certifyCPU(const c::Input&x,const mesh::PreparedMesh&p,const Authority&a,Domain domain)noexcept{
 c::ErrorEnvelope e{};if(domain!=Domain::CPUBinary32NearestHelperL1Two||!p.ready()||!a.source||a.source>12||!b::equal(a.candidate,b::v7_backend::QualifiedSources[a.source-1].candidate)||x.error.driverContractID!=CPUModelID||x.error.sourceContractID!=sourceID(a.source)||!fixedMatrixCamera(x))return e;
 if(!c::identified(x.object)||!c::identified(x.error)||!x.lightSnapshotSerial||x.object.meshRevision!=p.revision()||!sameGeometry(x.geometry,p.computed())||!coherent(x,p,a))return e;
 // Fixed immutable layout data only. Source bytes/digest/metadata are known;
 // coherent caller-supplied arbitrary AABBs never create this model contract.
 bool known=false;for(u32 i=0;i<4;i++){const auto&f=meshFixtures[i];const auto digest=b::v7_backend::digest(f.semanticSHA);bool equal=true;for(u32 j=0;j<32;j++)equal&=digest.bytes[j]==p.computed().semanticSHA256.bytes[j];if(equal&&p.revision()==i+1&&p.positions().data==f.vertex&&p.positions().byteLength==f.vertexBytes&&p.positions().offset==f.positionOffset&&p.positions().stride==f.stride&&p.positions().vertexCount==3&&p.draw().mode==static_cast<m::DrawMode>(f.mode)&&p.draw().first==0&&p.draw().count==3&&p.indices().data==f.index&&p.indices().byteLength==f.indexBytes&&p.indices().offset==f.indexOffset&&p.indices().indexCount==f.indexCount)known=true;}if(!known)return e;
 for(u32 i=0;i<3;i++)if(x.activeMask&(1u<<i))if(!c::finite(x.lights[i].center)||!c::finite(x.lights[i].radius)||x.lights[i].radius<=1.e-4f||x.lights[i].radius>4.f||b::abs(x.lights[i].center.x)>1048576||b::abs(x.lights[i].center.y)>1048576||b::abs(x.lights[i].center.z)>1048576)return e;
 e.provided=1;e.object=x.object;e.error=x.error;e.lightSnapshotSerial=x.lightSnapshotSerial;e.activeMask=x.activeMask;e.meshSHA256=x.geometry.semanticSHA256;e.camera=x.camera;
 for(u32 i=0;i<16;i++)e.matrix[i]=x.matrix[i];for(u32 i=0;i<3;i++)e.lights[i]=x.lights[i];
 // Non-tunable conservative CPU-model bound; see MODEL-CONTRACT.md. Unknown
 // GPU interpolation/driver execution cannot use this CPUModelID certificate.
 e.worldDistanceSlack=64.;return e;
}
inline Plan evaluate(const mesh::PreparedMesh&p,const Authority&a,const b::relative_v6::ObjectAnchor&object,const b::InputSnapshot&snapshot,Domain domain,u32 staleProbe=0)noexcept{
 Plan out{};out.snapshot=snapshot;auto&x=out.numeric;u8 valid=0,dynamic=0,spots=0;
 if(!b::mask(snapshot.validMask,valid)||!b::mask(snapshot.dynamicMask,dynamic)||!b::mask(snapshot.spotMask,spots)||!b::relative_v6::range_v1::activeSourcesSafe(snapshot)){out.quarantine=true;return out;}
 x.object={a.geometry.entity,a.geometry.serial,p.revision(),a.transformSerial};x.error={a.geometry.frame,a.ticket.epoch,a.ticket.generation,sourceID(a.source),CPUModelID,a.camera.serial};x.lightSnapshotSerial=a.lightSnapshotSerial;x.activeMask=dynamic;x.geometry=p.computed();x.camera={a.camera.world.x,a.camera.world.y,a.camera.world.z};for(u32 i=0;i<16;i++)x.matrix[i]=object.matrix[i];for(u32 i=0;i<3;i++)x.lights[i]={{snapshot.lights[i].position.x,snapshot.lights[i].position.y,snapshot.lights[i].position.z},snapshot.lights[i].radius};
 const bool objectMatches=object.frame==a.geometry.frame&&object.context==a.ticket.epoch&&object.entity==a.geometry.entity&&object.geometrySerial==a.geometry.serial&&snapshot.frame==a.geometry.frame&&snapshot.targetEntity==a.geometry.entity;
 if(objectMatches)out.envelope=certifyCPU(x,p,a,domain);
 if(staleProbe==1)out.envelope.provided=0;if(staleProbe==2)++out.envelope.error.cameraSerial;if(staleProbe==3)++out.envelope.error.contextSerial;if(staleProbe==4)++out.envelope.error.sourceContractID;
 out.result=c::cull(x,out.envelope);out.quarantine=out.result.status==c::Status::Quarantine||!p.ready();if(out.quarantine)return out;
 if(out.result.status==c::Status::Qualified){const u8 keep=u8(out.result.proposedMask);out.snapshot.validMask=double(valid&keep);out.snapshot.dynamicMask=double(dynamic&keep);out.snapshot.spotMask=double(spots&keep);for(u32 i=0;i<3;i++)if(!(keep&(1u<<i)))out.snapshot.lights[i]={};}
 return out;
}
}
