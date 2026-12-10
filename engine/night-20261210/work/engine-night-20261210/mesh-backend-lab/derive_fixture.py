"""NEW fixture copy only; frozen backend/mesh/old fixture stay unchanged."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1];A=R/'android';OLD=N/'light-transport-v7/android'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 A.mkdir(exist_ok=True);raw=(OLD/'fixture_body.inc').read_bytes();s=raw.decode()
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('using namespace rrp::night;','using namespace rrp::night;\nnamespace ml=rrp::night::mesh_backend_lab;namespace mb=rrp::night::mesh_bounds_v1;static ml::PreparedMesh preparedMeshes[4]{};')
 rep('float shift{},objectOffset{};','float shift{},objectOffset{};unsigned meshIndex{};bool originalOnly{};')
 rep('bool bindFails{};', 'std::array<GLuint,4>meshVBO{},meshIBO{};unsigned candidateBufferUploads{},quarantinedNewMeshes{},quarantineOriginals{},computedBoundDraws{};\n bool bindFails{};')
 needle=' bool thread(){'
 upload=''' bool uploadMesh(unsigned index,const ml::PreparedMesh&prepared){
  check(thread(),"meshUploadConsumerThread");if(!prepared.ready()){++quarantinedNewMeshes;return false;}
  const auto&f=meshFixtures[index];auto vb=prepared.vertexBytes(),ib=prepared.indexBytes();check(vb.data==f.vertex&&vb.size==f.vertexBytes,"sameOwnedCPUVertexPointerAndLengthToGL");
  const auto equalDigest=[](const mb::Digest&d,const char*expected){const auto want=bk::digest(expected);for(unsigned j=0;j<32;j++)if(d.bytes[j]!=want.bytes[j])return false;return true;};
  check(equalDigest(prepared.computed().semanticSHA256,f.semanticSHA)&&equalDigest(prepared.vertexSHA(),f.vertexSHA),"computedSemanticAndWholeStorageSHA");
  glGenBuffers(1,&meshVBO[index]);glBindBuffer(GL_ARRAY_BUFFER,meshVBO[index]);glBufferData(GL_ARRAY_BUFFER,vb.size,vb.data,GL_STATIC_DRAW);++candidateBufferUploads;GLint bytes=0;glGetBufferParameteriv(GL_ARRAY_BUFFER,GL_BUFFER_SIZE,&bytes);check(bytes==GLint(vb.size),"actualVertexUploadExtent");
  if(ib.size){check(ib.data==f.index&&ib.size==f.indexBytes&&equalDigest(prepared.indexSHA(),f.indexSHA),"sameOwnedCPUIndexBytesToGL");glGenBuffers(1,&meshIBO[index]);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,meshIBO[index]);glBufferData(GL_ELEMENT_ARRAY_BUFFER,ib.size,ib.data,GL_STATIC_DRAW);++candidateBufferUploads;glGetBufferParameteriv(GL_ELEMENT_ARRAY_BUFFER,GL_BUFFER_SIZE,&bytes);check(bytes==GLint(ib.size),"actualIndexUploadExtent");}
  check(glGetError()==GL_NO_ERROR,"validatedMeshUploadClean");return true;
 }
'''
 assert s.count(needle)==1;s=s.replace(needle,upload+needle)
 rep('glBindBuffer(GL_ARRAY_BUFFER,vbo);for(const auto a:std::array<std::array<unsigned,3>,3>{{{0,3,0},{1,4,12},{2,2,28}}}){glEnableVertexAttribArray(a[0]);glVertexAttribPointer(a[0],a[1],GL_FLOAT,GL_FALSE,36,reinterpret_cast<void*>(static_cast<size_t>(a[2])));}', 'const auto&f=meshFixtures[data.meshIndex];check(data.originalOnly||preparedMeshes[data.meshIndex].ready(),"candidateUsesPreparedMesh");glBindBuffer(GL_ARRAY_BUFFER,data.originalOnly?vbo:meshVBO[data.meshIndex]);const unsigned stride=data.originalOnly?36:f.stride,pos=data.originalOnly?0:f.positionOffset,color=data.originalOnly?12:f.colorOffset,uv=data.originalOnly?28:f.uvOffset;for(const auto a:std::array<std::array<unsigned,3>,3>{{{0,3,pos},{1,4,color},{2,2,uv}}}){glEnableVertexAttribArray(a[0]);glVertexAttribPointer(a[0],a[1],GL_FLOAT,GL_FALSE,stride,reinterpret_cast<void*>(static_cast<size_t>(a[2])));}')
 rep('glDrawArrays(GL_TRIANGLES,0,3);++draws;', 'if(!data.originalOnly&&f.mode){glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,meshIBO[data.meshIndex]);glDrawElements(GL_TRIANGLES,3,f.mode==1?GL_UNSIGNED_SHORT:GL_UNSIGNED_INT,reinterpret_cast<void*>(static_cast<size_t>(f.indexOffset)));}else glDrawArrays(GL_TRIANGLES,0,3);++draws;')
 rep('NativeDraw actual=expected;', 'const auto&parsed=preparedMeshes[expected.meshIndex].computed();bool digestSame=true;for(unsigned j=0;j<32;j++)digestSame&=draw.submission.bounds.meshDigest.bytes[j]==parsed.semanticSHA256.bytes[j]&&draw.submission.range.meshDigest.bytes[j]==parsed.semanticSHA256.bytes[j]&&draw.submission.raster.meshDigest.bytes[j]==parsed.semanticSHA256.bytes[j];check(digestSame&&draw.submission.bounds.localAbs.x==parsed.localAbs.x&&draw.submission.bounds.localAbs.y==parsed.localAbs.y&&draw.submission.bounds.localAbs.z==parsed.localAbs.z,"allThreeFullDigestsAndComputedBoundsBoundToDraw");++h.computedBoundDraws;NativeDraw actual=expected;')
 rep('h.images[id]=h.render(h.native(draw.source),draw);', 'auto knownOriginal=draw;knownOriginal.originalOnly=true;knownOriginal.meshIndex=0;h.images[id]=h.render(h.native(draw.source),knownOriginal);')
 rep('glUseProgram(0);for(GLuint p:allPrograms)', 'glUseProgram(0);for(GLuint p:meshVBO)if(p)glDeleteBuffers(1,&p);for(GLuint p:meshIBO)if(p)glDeleteBuffers(1,&p);for(GLuint p:allPrograms)')
 rep('const std::array<float,16>&matrix,unsigned fault)', 'const std::array<float,16>&matrix,unsigned fault,unsigned meshIndex)')
 rep('const auto digest=bk::digest(meshSHA256);s.range={ticket,id,camera.serial,1,1,digest};s.bounds={geometry.entity,geometry.serial,1,digest,{1,1,1}};s.raster={ticket,geometry.frame,id,geometry.serial,camera.serial,1,1,digest,2,1,1,1,1,1};', 'const auto converted=preparedMeshes[meshIndex].forDraw(geometry);pcheck(converted.accepted,102);s.bounds=converted.bounds;const auto digest=s.bounds.meshDigest;const auto revision=preparedMeshes[meshIndex].revision();s.range={ticket,id,camera.serial,revision,1,digest};s.raster={ticket,geometry.frame,id,geometry.serial,camera.serial,revision,1,digest,2,1,1,1,1,1};')
 rep('Harness h(vbo,texture);Worker worker;', 'if(!token(extensions,"GL_OES_element_index_uint")){glDeleteTextures(1,&texture);glDeleteBuffers(1,&vbo);eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);return 3;}Harness h(vbo,texture);Worker worker;worker.post([&]{for(unsigned j=0;j<4;j++){const auto&f=meshFixtures[j];preparedMeshes[j]=ml::PreparedMesh::prepare({f.vertex,f.vertexBytes,f.positionOffset,f.stride,3},{f.index,f.indexBytes,f.indexOffset,f.indexCount},{static_cast<mb::DrawMode>(f.mode),0,3},j+1);pcheck(preparedMeshes[j].ready(),110+j);}});check(token(extensions,"GL_OES_element_index_uint"),"ownedDriverUnsignedIntElementsCapability");for(unsigned j=0;j<4;j++)check(h.uploadMesh(j,preparedMeshes[j]),"preparedTriangleUploaded");')
 rep('float objectOffset=0){const u64 id=', 'float objectOffset=0,unsigned meshIndex=0){const u64 id=')
 rep('input.lights[0].position.x,shift,objectOffset};', 'input.lights[0].position.x,shift,objectOffset,meshIndex,false};')
 rep('id,g,input,matrix,fault);', 'id,g,input,matrix,fault,meshIndex);')
 needle=' h.runtime->backend.invalidateAll();h.failAt='
 extra=''' // All four physical layouts render the SAME parsed semantic geometry.
 for(unsigned meshIndex=0;meshIndex<4;meshIndex++){send(1001,b::GeometryRole::World3D,0,false,false,0,0,meshIndex);send(1001,b::GeometryRole::World3D,0,false,false,0,.125f,meshIndex);send(1001,b::GeometryRole::Other,0,false,false,0,0,meshIndex);}
 // Reject NEW bad spans before candidate GL; original uses separate valid A.
 for(unsigned bad=0;bad<6;bad++){ml::PreparedMesh rejected{};worker.post([&]{const auto&f=meshFixtures[0];mb::PositionSpan p{f.vertex,f.vertexBytes,f.positionOffset,f.stride,3};mb::IndexSpan index{};mb::DrawRange d{mb::DrawMode::Arrays,0,3};unsigned char corrupted[108]{};for(unsigned j=0;j<108;j++)corrupted[j]=f.vertex[j];const unsigned char invalidIndex[]{3,0,1,0,2,0};if(bad==0)p.data=nullptr;if(bad==1)p.byteLength=11;if(bad==2)p.offset=~u64(0);if(bad==3)p.stride=11;if(bad==4){corrupted[0]=0;corrupted[1]=0;corrupted[2]=0xc0;corrupted[3]=0x7f;p.data=corrupted;}if(bad==5){index={invalidIndex,6,0,3};d.mode=mb::DrawMode::ElementsU16;}rejected=ml::PreparedMesh::prepare(p,index,d,100+bad);pcheck(!rejected.ready(),120+bad);});const unsigned before=h.candidateBufferUploads,owned=h.ownedCalls;check(!h.uploadMesh(0,rejected)&&h.candidateBufferUploads==before&&h.ownedCalls==owned,"quarantinedNewMeshNoCandidateGLUploadDrawOrReadback");const u64 id=nextDraw++;auto matrix=identity();h.originals[id]={matrix,camera,1,0,0,0,0,true};Harness::onOriginal(&h,tickets[1001],id);++h.quarantineOriginals;}
'''
 assert s.count(needle)==1;s=s.replace(needle,extra+needle)
 rep('"{\\"schema\\":\\"rrp-native-v7-cached-backend-Android-GLES2-fixture-v1\\",', '"{\\"schema\\":\\"rrp-owned-computed-mesh-v7-backend-Android-GLES2-fixture-v1\\",')
 # Insert new fields before existing checks; preserve old raw counters as history.
 rep('<<",\\"checks\\":"<<checks', '<<",\\"computedMeshFixtures\\":4,\\"candidateBufferUploads\\":"<<h.candidateBufferUploads<<",\\"quarantinedNewMeshes\\":"<<h.quarantinedNewMeshes<<",\\"quarantineOriginalsSeparateValidGeometry\\":"<<h.quarantineOriginals<<",\\"computedBoundsDraws\\":"<<h.computedBoundDraws<<",\\"checks\\":"<<checks')
 (A/'fixture_body.inc').write_text(s)
 prep=(OLD/'prepare_fixture.py').read_text();prep=prep.replace("backend=T/'backend.h'","backend=N/'light-transport-v7/backend.h'").replace("policy=T/'source-policy.json'","policy=N/'light-transport-v7/source-policy.json'").replace("T/'qualified_sources_v7.h'","N/'light-transport-v7/qualified_sources_v7.h'")
 prep=prep.replace("R/'derive_fixture.py'","T/'derive_fixture.py'")
 prep=prep.replace('R/'+'fixture-derivation.json', 'R/fixture-derivation.json') if False else prep
 prep=prep.replace('#include "../qualified_sources_v7.h"','#include "../../light-transport-v7/qualified_sources_v7.h"\\n#include "../prepared_mesh.h"\\n#include "../mesh_fixtures.h"')
 prep=prep.replace("for p in(prefixPath,header,body,cpp,helperPath,targetPath):", "for p in(prefixPath,header,body,cpp,helperPath,targetPath,T/'prepared_mesh.h',T/'mesh_fixtures.h',T/'mesh-fixtures.json',T/'prepare_fixtures.py',N/'mesh-bounds-v1/mesh_bounds.h',N/'mesh-bounds-v1/range_adapter.h',N/'mesh-bounds-v1/proof.json',T/'build/r-0711c921/report.json'):")
 prep=prep.replace('rrp-v7-cached-backend-Android-fixture-build-v1','rrp-owned-mesh-computed-bounds-v7-backend-fixture-build-v1')
 (A/'prepare_fixture.py').write_text(prep)
 deriv={'schema':'owned-computed-mesh-v7-fixture-derivation-v1','upstreamBody':{'path':(OLD/'fixture_body.inc').relative_to(W).as_posix(),'sha256':sha(raw)},'newBodySHA256':sha((A/'fixture_body.inc').read_bytes()),'generatorSHA256':sha(Path(__file__).read_bytes()),'newSourceOnly':True,'sameReferencedGeometryAcrossFourLayouts':True,'newCandidateSpanQuarantineBeforeGL':True,'originalUsesSeparateKnownValidGeometry':True,'frozenFilesChanged':False}
 (A/'fixture-derivation.json').write_text(json.dumps(deriv,indent=2)+'\n');print(json.dumps({'bodySHA256':deriv['newBodySHA256'],'derivationSHA256':sha((A/'fixture-derivation.json').read_bytes())}))
if __name__=='__main__':main()
