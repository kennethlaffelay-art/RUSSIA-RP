#pragma once
#include "mesh_bounds.h"
#include "../lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h"
namespace rrp::night::mesh_bounds_v1 {
namespace range=rrp::night::lights::relative_v6::range_v1;
// Caller-owned identity, not discovered or authenticated by the span parser.
struct TrustedGeometryLease{u64 entity{},geometrySerial{},meshRevision{};};
struct GeometryResult{bool accepted{};range::GeometryBounds bounds{};};
inline GeometryResult toGeometryBounds(const Result&mesh,const TrustedGeometryLease&lease)noexcept{
 if(mesh.accepted!=1||!mesh.referencedCount||!lease.entity||!lease.geometrySerial||!lease.meshRevision)return {};
 const float value[3]{mesh.localAbs.x,mesh.localAbs.y,mesh.localAbs.z};for(float x:value)if(!rrp::night::lights::finite(x)||x<0||x>range::LocalLimit)return {};
 rrp::night::lights::Digest digest{};bool nonzero=false;for(u32 j=0;j<32;j++){digest.bytes[j]=mesh.semanticSHA256.bytes[j];nonzero|=digest.bytes[j]!=0;}if(!nonzero)return {};
 GeometryResult out{};out.accepted=true;out.bounds={lease.entity,lease.geometrySerial,lease.meshRevision,digest,{mesh.localAbs.x,mesh.localAbs.y,mesh.localAbs.z}};return out;
}
}
