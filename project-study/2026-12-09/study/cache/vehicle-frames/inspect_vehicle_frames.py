"""Bounded selected vehicle FrameList reads; no geometry/TEXDB/native execution.

Whole IMG/DFF hashes are explicitly inherited from closed receipts. Fresh bytes
are root/child headers and FrameList chunks only, plus candidate IMG directories.
Serialized frame records are 56 bytes, not native 64-byte RwMatrix objects.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, math, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4];R=W/'work/resource-import-20261207/models-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
class Reader:
 def __init__(self,path):self.f=path.open('rb');self.bytes=0;self.reads=0
 def read(self,offset,size):
  assert 0<=size<=256*1024;self.f.seek(offset);data=self.f.read(size);assert len(data)==size;self.bytes+=size;self.reads+=1;return data
 def close(self):self.f.close()
def img_index(reader,path):
 head=reader.read(0,8);assert head[:4]==b'VER2';count=struct.unpack_from('<I',head,4)[0];assert 0<count<20000
 raw=reader.read(8,count*32);out={}
 for sector,stream,archive,name in struct.iter_unpack('<IHH24s',raw):
  name=name.split(b'\0',1)[0].decode('ascii').lower();assert name not in out
  off=sector*2048;size=(stream or archive)*2048;assert 8+count*32<=off and off+size<=path.stat().st_size
  out[name]={'offset':off,'allocatedBytes':size}
 return out
def chunk_header(data,at,limit):
 assert 0<=at<=limit-12;cid,size,version=struct.unpack_from('<3I',data,at);end=at+12+size;assert end<=limit
 return {'id':cid,'header':at,'start':at+12,'end':end,'size':size,'version':version}
def children(data,start,end):
 out=[];at=start
 while at<end:
  c=chunk_header(data,at,end);out.append(c);at=c['end']
 assert at==end;return out
def read_frames(reader,entry,expectedRootBytes):
 before=(reader.bytes,reader.reads);root=reader.read(entry['offset'],12);cid,n,version=struct.unpack('<3I',root)
 assert cid==0x10 and n+12==expectedRootBytes and n+12<=entry['allocatedBytes']
 at=12;found=None;headers=0
 while at<expectedRootBytes:
  head=reader.read(entry['offset']+at,12);headers+=1;kind,size,ver=struct.unpack('<3I',head);end=at+12+size
  assert end<=expectedRootBytes
  if kind==0xe:
   assert size+12<=256*1024;raw=head+reader.read(entry['offset']+at+12,size);found=(at,raw);break
  at=end
 assert found is not None,'No direct FrameList in selected clump'
 at,data=found;rootframe=chunk_header(data,0,len(data));cc=children(data,12,len(data));st=next(c for c in cc if c['id']==1)
 n=struct.unpack_from('<I',data,st['start'])[0];assert 0<n<=4096 and st['size']==4+56*n
 extensions=[c for c in cc if c['id']==3];assert len(extensions)==n
 frames=[]
 for i,ext in enumerate(extensions):
  offset=st['start']+4+i*56;values=struct.unpack_from('<12fiI',data,offset);plugins=children(data,ext['start'],ext['end']);names=[]
  for pl in plugins:
   if pl['id']==0x253f2fe:
    raw=data[pl['start']:pl['end']];assert len(raw)<=512;name=raw.split(b'\0',1)[0]
    names.append({'rawPluginBytes':len(raw),'rawPluginSHA256':sha(raw),'byteNameHex':name.hex(),'nameLatin1':name.decode('latin1'),'ASCII':all(32<=v<127 for v in name),'trailingNULOrPaddingBytes':len(raw)-len(name)})
  assert len(names)<=1
  frames.append({'index':i,'parent':values[12],'serializedFlags':hex(values[13]),'name':names[0]['nameLatin1']if names else None,'namePlugin':names[0]if names else None,
   'right':list(values[0:3]),'up':list(values[3:6]),'at':list(values[6:9]),'position':list(values[9:12]),'serializedRecordSHA256':sha(data[offset:offset+56]),'pluginIDs':[hex(c['id'])for c in plugins]})
 return {'FrameListOffsetInDFF':at,'FrameListBytes':len(data),'FrameListSHA256':sha(data),'rootVersion':hex(version),'frameListVersion':hex(rootframe['version']),'frameCount':n,'frames':frames,
  'freshReadBytes':reader.bytes-before[0],'freshReadCalls':reader.reads-before[1],'childHeadersBeforeOrIncludingFrameList':headers,'wholeDFFReadOrRehashed':False}
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def transformed(basis,v):return [sum(basis[j][i]*v[j]for j in range(3))for i in range(3)]
def analyze(data,atomics):
 fs=data['frames'];n=len(fs);errors=[];roots=[];names=collections.defaultdict(list);childrenmap=collections.defaultdict(list)
 for f in fs:
  i=f['index'];p=f['parent']
  if p==-1:roots.append(i)
  elif not 0<=p<n or p==i:errors.append({'kind':'invalid-parent','frame':i,'parent':p})
  else:childrenmap[p].append(i)
  vals=f['right']+f['up']+f['at']+f['position'];finite=all(math.isfinite(x)for x in vals)
  if not finite:errors.append({'kind':'non-finite-matrix','frame':i})
  basis=[f['right'],f['up'],f['at']];det=dot(basis[0],cross(basis[1],basis[2]))if finite else None
  f['matrixDiagnostics']={'allFinite':finite,'axisLengths':[math.sqrt(dot(v,v))for v in basis]if finite else None,'determinant':det,'singularEpsilon1e9':abs(det)<1e-9 if det is not None else None,'mirrored':det<0 if det is not None else None,
   'notAutomaticallyInvalid':'Scale/mirror/shear may be intentional; no normalization or automatic repair is performed.'}
  if f['name']is not None:names[f['name']].append(i)
 seen={};memo={};visiting=set()
 def compose(i):
  if i in memo:return memo[i]
  if i in visiting:errors.append({'kind':'parent-cycle','frame':i});return None
  visiting.add(i);f=fs[i];p=f['parent'];basis=[f['right'],f['up'],f['at']]
  if p==-1:result=(basis,f['position'],0)
  elif not 0<=p<n or p==i:result=None
  else:
   previous=compose(p)
   if previous is None:result=None
   else:
    pb,pp,depth=previous;bp=[transformed(pb,v)for v in basis];delta=transformed(pb,f['position']);result=(bp,[pp[j]+delta[j]for j in range(3)],depth+1)
  visiting.remove(i);memo[i]=result;return result
 for f in fs:
  result=compose(f['index'])
  f['rootRelativeDerivedOrigin']=result[1]if result else None;f['hierarchyDepth']=result[2]if result else None;f['children']=childrenmap[f['index']]
  f['atomicBindingsFromSealedMetadata']=[a for a in atomics if a['frame']==f['index']]
 for a in atomics:
  if not 0<=a['frame']<n:errors.append({'kind':'atomic-frame-outside-list','binding':a})
 named=[f for f in fs if f['name']]
 groups={
  'wheelRelated':[f['index']for f in named if'wheel'in f['name'].casefold()],
  'doorRelated':[f['index']for f in named if'door'in f['name'].casefold()],
  'lightRelated':[f['index']for f in named if any(v in f['name'].casefold()for v in('light','lamp'))],
  'rotorPropRelated':[f['index']for f in named if any(v in f['name'].casefold()for v in('rotor','prop','rudder','aileron','elevator'))],
  'damageOrComponentRelated':[f['index']for f in named if any(v in f['name'].casefold()for v in('bonnet','boot','bump','windscreen','chassis'))],
  'dummyNamed':[f['index']for f in named if'dummy'in f['name'].casefold()]}
 return {'structuralErrors':errors,'roots':roots,'rootNames':[fs[i]['name']for i in roots],'maximumHierarchyDepth':max((f['hierarchyDepth']for f in fs if f['hierarchyDepth']is not None),default=None),
  'duplicateExactNames':{k:v for k,v in names.items()if len(v)>1},'unnamedFrames':[f['index']for f in fs if f['name']is None],
  'forwardParentLinks':[{'frame':f['index'],'parent':f['parent']}for f in fs if f['parent']>=f['index']],
  'singularFrameCount':sum(bool(f['matrixDiagnostics']['singularEpsilon1e9'])for f in fs),'mirroredFrameCount':sum(bool(f['matrixDiagnostics']['mirrored'])for f in fs),
  'nameSubstringGroups':groups,'classificationRule':'Observed name-substring groups only, not required part counts or actual native assignments.'}
def main():
 attrpath=W/'work/project-study-20261209/study/engine/model-attributes/attributes.json';attrs=json.loads(attrpath.read_text('utf8'));models=[m for m in attrs['models']if m['kind']=='vehicle'];assert len(models)==73
 indexpath=R/'model-entry-index.json';index=json.loads(indexpath.read_text('utf8'));byname={r['name'].lower():r for r in index if r['container']=='CARS.img'}
 receiptpath=R/'extracted-resources.json';receipts=json.loads(receiptpath.read_text('utf8'));source=next(r for r in receipts if r['path']=='CARS.img');sourcepath=R/'extracted/CARS.img';assert sourcepath.stat().st_size==source['bytes']
 readers={'source':Reader(sourcepath)};banks={};sources=[{'role':'donor source','path':sourcepath.relative_to(W).as_posix(),'bytes':source['bytes'],'inheritedWholeFileSHA256':source['sha256'],'wholeFileRehashed':False,'receipt':pin(receiptpath)}]
 for bank in attrs['banks']:
  if bank['path'].endswith('loader_skin.img'):continue
  path=W/bank['path'];assert path.stat().st_size==bank['bytes'];key=path.name;readers[key]=Reader(path);banks[key]={'path':path,'reader':readers[key],'index':img_index(readers[key],path)}
  sources.append({'role':'current candidate overlay','path':bank['path'],'bytes':bank['bytes'],'inheritedWholeFileSHA256':bank['expectedWholeFileSHA256FromReceipt'],'wholeFileRehashed':False,'receipt':pin(attrpath)})
 rows=[]
 try:
  for model in models:
   before=read_frames(readers['source'],byname[model['source'].lower()],model['sourceRootBytes']);assert before['frameCount']==model['frames'];summary=analyze(before,model['atomics']);after=[]
   for proof in model['after']:
    key=Path(proof['bank']).name;bank=banks[key];current=read_frames(bank['reader'],bank['index'][model['target'].lower()],proof['rootBytes'])
    assert current['FrameListSHA256']==before['FrameListSHA256']and current['FrameListBytes']==before['FrameListBytes']
    after.append({'bank':proof['bank'],'inheritedWholeDFFSHA256':proof['sha256'],'FrameListOffsetInDFF':current['FrameListOffsetInDFF'],'FrameListBytes':current['FrameListBytes'],'freshFrameListSHA256':current['FrameListSHA256'],'freshFrameListByteExactToDonor':True,'freshReadBytes':current['freshReadBytes'],'freshReadCalls':current['freshReadCalls'],'wholeDFFRehashed':False,'entryOffset':bank['index'][model['target'].lower()]['offset']})
   rows.append({'targetID':model['targetID'],'targetDFF':model['target'],'donorSourceDFF':model['source'],'inheritedSourceDFFSHA256':model['sourceSHA256'],'inheritedCandidateDFFSHA256':model['candidateSHA256'],'sourceEntryOffset':byname[model['source'].lower()]['offset'],'sourceRootBytes':model['sourceRootBytes'],
    'atomicsFromSealedMetadata':model['atomics'],'geometryChunkCountFromSealedMetadata':len(model['geometry']),'sourceFrameList':before,'structural':summary,'currentOverlays':after})
 finally:
  for reader in readers.values():reader.close()
 report={'schema':'rrp-selected73-vehicle-serialized-frames-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'selectedVehicles':73,'productModified':False,'GameNativeOrGeometryExecuted':False,
  'sources':sources,'freshReads':{key:{'bytes':r.bytes,'readCalls':r.reads}for key,r in readers.items()},'freshTotalBytesRead':sum(r.bytes for r in readers.values()),
  'inheritedIdentityRule':'Whole IMG and whole DFF hashes are inherited from pinned closed receipts. Only selected FrameList chunks/root headers plus candidate IMG directories are freshly read and hashed here.',
  'serializedLayout':{'frameListChunkID':'0xe','structChunkID':'0x1','countBytes':4,'recordBytes':56,'recordFields':'12 float32 (right/up/at/position), int32 parent, uint32 serialized flags','nodeNamePluginID':'0x253f2fe','isNative64ByteRwMatrix':False},
  'rootRelativeComposition':'Host double-precision derived origins use basis vectors: P.pos + P.right*local.x + P.up*local.y + P.at*local.z. This is serialized hierarchy analysis, not a native ABI/matrix fixture or game placement proof.',
  'summary':{'frames':sum(m['sourceFrameList']['frameCount']for m in rows),'overlaysFrameListsFreshlyMatched':sum(len(m['currentOverlays'])for m in rows),'modelsWithStructuralErrors':sum(bool(m['structural']['structuralErrors'])for m in rows),'allFrameMatricesFinite':all(f['matrixDiagnostics']['allFinite']for m in rows for f in m['sourceFrameList']['frames']),'modelsWithDuplicateExactNames':sum(bool(m['structural']['duplicateExactNames'])for m in rows),'totalMirroredFrames':sum(m['structural']['mirroredFrameCount']for m in rows),'totalSingularFrames':sum(m['structural']['singularFrameCount']for m in rows)},
  'models':rows,'inputPins':[pin(attrpath),pin(indexpath),pin(receiptpath),pin(Path(__file__))],
  'limits':['No DFF geometry, vertex, texture, skin influence or collision payload is newly parsed. Existing atomic-to-frame metadata is reused from the sealed attributes report.','No complete IMG/DFF rehash; inherited whole-file identity and fresh bounded-byte scope are explicit for every source/counterpart.','Name substring categories are observations; cars, bikes, aircraft, helicopters, trailers, trains, hovercraft and special models need their own templates. No universal four-wheel rule is applied.','Matrix diagnostics do not automatically invalidate mirror/scale/shear, collapse the hierarchy or change pivot. Unknown plugins are identified by header ID but not decoded.','Host root-relative origins are not a proof of native global transform, dynamic wheel/door/rotor movement, physics, collision alignment or rendering.','No asset output/export, Game/native object creation, renderer, AVD, production or shared source changes.']}
 p=OUT/'vehicle-frames-raw.json';p.write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'selectedVehicles':73,'freshBytes':report['freshTotalBytesRead'],'summary':report['summary']}))
if __name__=='__main__':main()
