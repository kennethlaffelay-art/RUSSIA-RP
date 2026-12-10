#pragma once
// Controlled immutable triangle upload/revision adapter, not Game ownership.
#include "../mesh-bounds-v1/range_adapter.h"
namespace rrp::night::mesh_backend_lab {
namespace mesh=mesh_bounds_v1;namespace lights=rrp::night::lights;
struct Bytes{const mesh::u8*data{};mesh::u64 size{};};
class PreparedMesh{
 mesh::PositionSpan positions_{};mesh::IndexSpan indices_{};mesh::DrawRange draw_{};
 mesh::Result computed_{};mesh::Digest vertexSHA_{},indexSHA_{};mesh::u64 revision_{};bool ready_{};
 static mesh::Digest digest(Bytes b)noexcept{mesh::SHA256 h;for(mesh::u64 i=0;i<b.size;i++)h.byte(b.data[i]);return h.finish();}
public:
 // Caller owns actual READABLE allocations of the declared lengths, immutable
 // until every upload/draw/revision user is finished. Numeric span checks cannot
 // authenticate an arbitrary pointer or a native GL buffer's ownership.
 static PreparedMesh prepare(mesh::PositionSpan p,mesh::IndexSpan i,mesh::DrawRange d,mesh::u64 revision)noexcept{
  PreparedMesh out{};if(!revision||p.vertexCount!=3||d.count!=3)return out;
  const auto value=mesh::compute(p,i,d,3);if(value.accepted!=1)return out;
  const float a[]{value.localAbs.x,value.localAbs.y,value.localAbs.z};for(float x:a)if(!lights::finite(x)||x<0||x>4096)return out;
  out.positions_=p;out.indices_=i;out.draw_=d;out.computed_=value;out.revision_=revision;
  out.vertexSHA_=digest({p.data,p.byteLength});
  if(d.mode!=mesh::DrawMode::Arrays)out.indexSHA_=digest({i.data,i.byteLength});
  out.ready_=true;return out;
 }
 bool ready()const noexcept{return ready_;}
 Bytes vertexBytes()const noexcept{return ready_?Bytes{positions_.data,positions_.byteLength}:Bytes{};}
 Bytes indexBytes()const noexcept{return ready_&&draw_.mode!=mesh::DrawMode::Arrays?Bytes{indices_.data,indices_.byteLength}:Bytes{};}
 const mesh::Result&computed()const noexcept{return computed_;}
 const mesh::Digest&vertexSHA()const noexcept{return vertexSHA_;}
 const mesh::Digest&indexSHA()const noexcept{return indexSHA_;}
 const mesh::PositionSpan&positions()const noexcept{return positions_;}
 const mesh::IndexSpan&indices()const noexcept{return indices_;}
 const mesh::DrawRange&draw()const noexcept{return draw_;}
 mesh::u64 revision()const noexcept{return revision_;}
 mesh::GeometryResult forDraw(const lights::GeometryLease&geometry)const noexcept{
  if(!ready_)return {};return mesh::toGeometryBounds(computed_,{geometry.entity,geometry.serial,revision_});
 }
};
}
