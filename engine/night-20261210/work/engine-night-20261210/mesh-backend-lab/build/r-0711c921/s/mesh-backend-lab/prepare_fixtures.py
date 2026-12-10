"""Four owned layout fixtures, independent semantic/storage SHA and exact bytes."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 vertices=[[-.8,-.7,0],[.8,-.7,0],[0,.8,0]];rows=[];lines=['#pragma once','struct MeshFixture{const unsigned char*vertex;unsigned vertexBytes,positionOffset,stride,colorOffset,uvOffset;const unsigned char*index;unsigned indexBytes,indexOffset,indexCount,mode;const char*semanticSHA;const char*vertexSHA;const char*indexSHA;};']
 for n,(prefix,stride,mode,io)in enumerate(((0,36,0,0),(8,44,0,0),(0,36,1,2),(4,40,2,4))):
  vb=bytearray(stride*3)
  for j,position in enumerate(vertices):struct.pack_into('<9f',vb,j*stride+prefix,*position,.2,.25,.3,.8,.5,.5)
  ib=bytearray(io+(6 if mode==1 else 12 if mode==2 else 0))if mode else bytearray()
  if mode:struct.pack_into('<3H'if mode==1 else'<3I',ib,io,0,1,2)
  semantic=b'RRP-MB1\0'+struct.pack('<IQ',int(mode!=0),3)
  for j in range(3):semantic+=struct.pack('<Q',j)+bytes(vb[j*stride+prefix:j*stride+prefix+12])
  for label,data in(('v',vb),('i',ib)):
   if data:lines.append('static const unsigned char mesh'+str(n)+label+'[]={'+','.join(str(v)for v in data)+'};')
  row={'id':n,'vertexBytes':len(vb),'positionOffset':prefix,'stride':stride,'colorOffset':prefix+12,'uvOffset':prefix+28,'indexBytes':len(ib),'indexOffset':io,'indexCount':3 if mode else 0,'mode':mode,'semanticSHA256':sha(semantic),'wholeVertexSHA256':sha(vb),'wholeIndexSHA256':sha(ib)if mode else None,'localAbs':[struct.unpack('<f',struct.pack('<f',.8))[0]]*2+[0.]};rows.append(row)
 lines.append('static const MeshFixture meshFixtures[]={')
 for row in rows:
  n=row['id'];lines.append('{mesh'+str(n)+'v,'+','.join(str(row[k])for k in('vertexBytes','positionOffset','stride','colorOffset','uvOffset'))+','+('mesh'+str(n)+'i'if row['mode']else'nullptr')+','+','.join(str(row[k])for k in('indexBytes','indexOffset','indexCount','mode'))+','+','.join(json.dumps(row[k]or'')for k in('semanticSHA256','wholeVertexSHA256','wholeIndexSHA256'))+'},')
 lines.append('};');(R/'mesh_fixtures.h').write_text('\n'.join(lines)+'\n');(R/'mesh-fixtures.json').write_text(json.dumps({'schema':'owned-identical-triangle-four-layout-fixtures-v1','referencedGeometrySame':True,'rawImmutableOwnedBytes':True,'rows':rows,'generatorSHA256':sha(Path(__file__).read_bytes())},indent=2)+'\n');print(json.dumps({'fixtureHeaderSHA256':sha((R/'mesh_fixtures.h').read_bytes()),'fixtureManifestSHA256':sha((R/'mesh-fixtures.json').read_bytes())}))
if __name__=='__main__':main()
