"""Bounded COL-only validation. No full DFF/large IMG geometry parse or Game.
Reference layouts pinned in SOURCES.json; never imports donor/DragonFF scripts.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, math, struct
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
R = WS/'work/resource-import-20261207/models-audit'
OVERLAY = R/'candidate-production-overlay'
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(p.read_text('utf8'))
def parse_col(data, allow_headless=False):
 data = bytes(data)
 errors = []; reviews = []
 def need(start, size, label):
  if start < 0 or size < 0 or start+size > len(data): raise ValueError(label+' out of bounded payload')
 def unpack(fmt, pos):
  need(pos, struct.calcsize(fmt), 'structure'); return struct.unpack_from(fmt, data, pos)
 magic = data[:4]; version = {b'COLL':1,b'COL2':2,b'COL3':3,b'COL4':4}.get(magic)
 headless = version is None
 if headless:
  if not allow_headless: raise ValueError('unknown COL record signature')
  version = 1; pos = 0; name = None; modelid = None; declared = None
  reviews.append('Headless legacy-layout candidate; current mobile loader support is not established by this parser.')
 else:
  magic, declared, rawname, modelid = unpack('<4sI22sH',0)
  if declared+8 != len(data): errors.append('declared_size_mismatch')
  name = rawname.split(b'\0',1)[0].decode('ascii'); pos = 32
 values = unpack('<10f',pos); pos += 40
 if not all(math.isfinite(x) for x in values): errors.append('nonfinite_bounds')
 if version == 1: radius, center, bmin, bmax = values[0],values[1:4],values[4:7],values[7:10]
 else: bmin,bmax,center,radius = values[:3],values[3:6],values[6:9],values[9]
 if radius < 0: errors.append('negative_bound_radius')
 if any(a > b for a,b in zip(bmin,bmax)): errors.append('unordered_bound_AABB')
 counts = {}; offsets = {}; surfaces = collections.Counter(); inferred_vertices = 0; shadow_vertices = 0
 if version == 1:
  def block(stride,label):
   nonlocal pos
   count = unpack('<I',pos)[0]; pos += 4
   if count > 100000: raise ValueError('legacy count budget')
   need(pos, count*stride, label); begin = pos; pos += count*stride
   counts[label] = count; return begin,count
  spheres,n = block(20,'spheres')
  for i in range(n):
   v = unpack('<4f4B',spheres+i*20)
   if not all(math.isfinite(x) for x in v[:4]) or v[0] < 0: errors.append('invalid_legacy_sphere')
   surfaces[str(v[4])] += 1
  unknown = unpack('<I',pos)[0]; pos += 4; counts['unknownLegacyCount'] = unknown
  if unknown: reviews.append('Nonzero legacy unknown-count field; its semantics are not validated.')
  boxes,n = block(28,'boxes')
  for i in range(n):
   v = unpack('<6f4B',boxes+i*28)
   if not all(math.isfinite(x) for x in v[:6]) or any(v[j] > v[j+3] for j in range(3)): errors.append('invalid_legacy_box')
   surfaces[str(v[6])] += 1
  vertices,nv = block(12,'vertices'); inferred_vertices = nv
  for v in struct.iter_unpack('<3f',memoryview(data)[vertices:vertices+nv*12]):
   if not all(math.isfinite(x) for x in v): errors.append('nonfinite_legacy_vertex')
  faces,n = block(16,'faces')
  for a,b,c,material,flags,brightness,light in struct.iter_unpack('<3I4B',memoryview(data)[faces:faces+n*16]):
   if max(a,b,c) >= nv: errors.append('legacy_face_index_outside_vertices')
   surfaces[str(material)] += 1
  if pos != len(data): reviews.append('Legacy payload has trailing bytes; preserved, not reinterpreted.')
 else:
  h = unpack('<HHHBxIIIIIII',pos); pos += 36
  ns,nb,nf,nl,flags,os,ob,ol,ov,of,op = h
  counts.update(spheres=ns,boxes=nb,faces=nf,lines=nl)
  offsets.update(spheres=os,boxes=ob,lines=ol,vertices=ov,faces=of,trianglePlanes=op)
  shadow_faces = 0; osv = osf = 0
  if version >= 3: shadow_faces,osv,osf = unpack('<III',pos); pos += 12
  if version == 4: need(pos,4,'COL4 extra field'); pos += 4
  def region(offset,count,stride,label):
   absolute = offset+4
   if count and absolute < pos: errors.append(label+'_overlaps_header')
   need(absolute,count*stride,label)
   return absolute
  spheres = region(os,ns,20,'spheres'); boxes = region(ob,nb,28,'boxes'); faces = region(of,nf,8,'faces')
  for i in range(ns):
   v = unpack('<4f4B',spheres+i*20)
   if not all(math.isfinite(x) for x in v[:4]) or v[3] < 0: errors.append('invalid_new_sphere')
   surfaces[str(v[4])] += 1
  for i in range(nb):
   v = unpack('<6f4B',boxes+i*28)
   if not all(math.isfinite(x) for x in v[:6]) or any(v[j] > v[j+3] for j in range(3)): errors.append('invalid_new_box')
   surfaces[str(v[6])] += 1
  for a,b,c,material,light in struct.iter_unpack('<3H2B',memoryview(data)[faces:faces+nf*8]):
   inferred_vertices = max(inferred_vertices,a+1,b+1,c+1); surfaces[str(material)] += 1
  region(ov,inferred_vertices,6,'compressed_vertices')
  counts['inferredVerticesFromFaces'] = inferred_vertices
  if nl: reviews.append('Line/cone data is not decoded; offset only range-checked.')
  if ol: need(ol+4,1,'lines offset')
  if op: need(op+4,1,'triangle-plane offset')
  if flags & 8:
   ng = unpack('<I',of)[0]; groupstart = of-ng*28
   if groupstart < pos: errors.append('facegroups_overlap_header')
   need(groupstart,ng*28,'facegroups'); counts['faceGroups'] = ng
   for i in range(ng):
    group = unpack('<6f2H',groupstart+i*28)
    if not all(math.isfinite(x) for x in group[:6]) or group[6] > group[7] or group[7] >= nf: errors.append('invalid_facegroup')
  counts['shadowFaces'] = shadow_faces
  if version >= 3 and flags & 16:
   sf = region(osf,shadow_faces,8,'shadow_faces')
   maxindex = -1
   for a,b,c,material,light in struct.iter_unpack('<3H2B',memoryview(data)[sf:sf+shadow_faces*8]): maxindex = max(maxindex,a,b,c)
   shadow_vertices = maxindex+1; region(osv,shadow_vertices,6,'shadow_vertices')
   counts['inferredShadowVerticesFromFaces'] = shadow_vertices
  offsets.update(shadowVertices=osv,shadowFaces=osf)
 return {'format':'headless_legacy_candidate' if headless else magic.decode('ascii'),'versionReference':version,
  'recordName':name,'headerModelID':modelid,'bytes':len(data),'sha256':sha(data),'declaredBytesExcluding8':declared,
  'bounds':{'minimum':list(bmin),'maximum':list(bmax),'sphereCenter':list(center),'sphereRadius':radius},
  'counts':counts,'offsetsRangeCheckedOnly':offsets,'surfaceIDHistogram':dict(surfaces),
  'structuralErrors':sorted(set(errors)),'reviews':reviews,'runtimeQualified':False}

def col_library(data):
 pos = 0; rows = []
 while pos < len(data):
  if not any(data[pos:]): break
  if data[pos:pos+4] not in (b'COLL',b'COL2',b'COL3',b'COL4'):
   rows.append({'format':'unqualified_trailing_bytes','recordKind':'trailing_bytes','bytes':len(data)-pos,
                'sha256':sha(data[pos:]),'runtimeQualified':False}); break
  size = struct.unpack_from('<I',data,pos+4)[0]+8
  if size < 72 or pos+size > len(data): raise ValueError('COL library record size')
  try: result = parse_col(data[pos:pos+size])
  except (ValueError,struct.error,UnicodeDecodeError) as ex: result = {'format':data[pos:pos+4].decode('ascii'),'parseErrorType':type(ex).__name__,'bytes':size,'runtimeQualified':False}
  rows.append(result); pos += size
 return rows

def img_index(p):
 with p.open('rb') as f:
  h = f.read(8); assert h[:4] == b'VER2'; count = struct.unpack_from('<I',h,4)[0]; assert count < 20000
  raw = f.read(count*32); rows = {}
  for sector,stream,archive,name in struct.iter_unpack('<IHH24s',raw):
   name = name.split(b'\0',1)[0].decode('ascii').lower(); rows[name] = {'offset':sector*2048,'allocatedBytes':(stream or archive)*2048}
 return rows

def embedded(f,entry):
 # Only clump headers and its direct EXTENSION children; skip frames/geometries/atomics bodies.
 begin = entry['offset']; limit = begin+entry['allocatedBytes']
 f.seek(begin); cid,size,version = struct.unpack('<3I',f.read(12)); assert cid == 0x10 and begin+12+size <= limit
 end = begin+12+size; pos = begin+12; found = []
 while pos < end:
  f.seek(pos); cid,n,version = struct.unpack('<3I',f.read(12)); stop = pos+12+n; assert stop <= end
  if cid == 3:
   q = pos+12
   while q < stop:
    f.seek(q); pid,pn,pv = struct.unpack('<3I',f.read(12)); assert q+12+pn <= stop
    if pid == 0x253f2fa:
     assert pn <= 1024**2; payload = f.read(pn); assert len(payload) == pn; found.append(payload)
    q += 12+pn
  pos = stop
 return found

def main():
 inventory = read(OUT/'source-inventory.json'); attrs = read(WS/'work/project-study-20261209/study/engine/model-attributes/attributes.json')
 source_index = {(r['container'],r['name'].lower()):r for r in read(R/'model-entry-index.json')}
 vehicles = [m for m in attrs['models'] if m['kind']=='vehicle']; source = (R/'extracted/CARS.img').open('rb')
 banks = {}; handles = {}; selected = []; totalbytes = 0; afterchecks = 0
 try:
  for m in vehicles:
   before = embedded(source,source_index[(m['sourceContainer'],m['source'].lower())]); assert len(before) == 1
   b = before[0]; totalbytes += len(b)
   try: result = parse_col(b,allow_headless=True)
   except (ValueError,struct.error,UnicodeDecodeError) as ex: result = {'parseErrorType':type(ex).__name__,'bytes':len(b),'sha256':sha(b),'runtimeQualified':False}
   after = []
   for counterpart in m['after']:
    name = counterpart['bank']
    if name not in banks:
     p = OVERLAY/name; banks[name] = img_index(p); handles[name] = p.open('rb')
    values = embedded(handles[name],banks[name][m['target'].lower()]); assert len(values)==1 and values[0]==b
    afterchecks += 1; after.append({'bank':name,'collisionPayloadSHA256':sha(values[0]),'sourcePayloadByteExact':True})
   selected.append({'targetID':m['targetID'],'target':m['target'],'expectedWholeDFFSourceSHA256Inherited':m['sourceSHA256'],
                    'expectedWholeDFFCandidateSHA256Inherited':m['candidateSHA256'],'COL':result,'overlayChecks':after})
 finally:
  source.close()
  for f in handles.values(): f.close()
 small = []
 for item in inventory['smallFiles']:
  if not item.get('currentTargetPinMatched') or not item['targetPath'].endswith('.col'): continue
  data = (WS/item['path']).read_bytes(); assert sha(data)==item['sha256']
  small.append({'targetPath':item['targetPath'],'sha256':sha(data),'records':col_library(data)})
 sam = next(r for r in inventory['smallFiles'] if r['targetPath']=='texdb/SAMPCOL.img'); data = (WS/sam['path']).read_bytes(); assert sha(data)==sam['sha256']
 objects = []
 for entry in inventory['SAMPCOLDirectory']:
  payload = data[entry['offset']:entry['offset']+entry['allocatedBytes']]
  objects.append({'archiveEntry':entry['name'],'records':col_library(payload)})
 object_records = [r for bank in objects for r in bank['records']]
 summary = {'selectedVehicles':len(selected),'sourceCOLPayloadBytesRead':totalbytes,'overlayCOLPayloadsByteExact':afterchecks,
  'selectedFormatHistogram':dict(collections.Counter(r['COL'].get('format','unqualified') for r in selected)),
  'selectedParseErrors':sum('parseErrorType' in r['COL'] for r in selected),
  'selectedStructuralErrorRecords':sum(bool(r['COL'].get('structuralErrors')) for r in selected),
  'standaloneStockCOLRecords':sum(sum(r.get('recordKind')!='trailing_bytes' for r in f['records']) for f in small),
  'standaloneStockCOLTrailingSections':sum(sum(r.get('recordKind')=='trailing_bytes' for r in f['records']) for f in small),
  'SAMPCOLArchiveEntries':len(objects),
  'SAMPCOLRecords':len(object_records),'SAMPCOLFormatHistogram':dict(collections.Counter(r['format'] for r in object_records)),
  'SAMPCOLParseErrors':sum('parseErrorType' in r for r in object_records),
  'SAMPCOLStructuralErrorRecords':sum(bool(r.get('structuralErrors')) for r in object_records)}
 result = {'schema':'rrp-current-selected-collision-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'bounded_COL_structure_not_runtime','summary':summary,'selectedVehicles':selected,'standaloneStockCOL':small,'SAMPCOL':objects,
  'limits':['Only selected embedded COL payloads and small current-pinned standalone/SAMPCOL sources parsed; no full DFF/large IMG geometry parse.',
   'Whole DFF/large IMG hashes inherited from prior receipts; selected COL source/counterpart payloads freshly byte-compared.',
   'Structural fields follow pinned reference layouts, not proof actual mobile loader accepts every version/headless case.',
   'Bounds order/radius, region/index ranges and surface bytes checked. World placement, suspension, physics response, camera, shadows and gameplay remain unknown.',
   'No model/asset export, client/server/cache change, SQL, FTP, Game/GPU/VM/emulator execution.']}
 (OUT/'collision-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 (OUT/'aggregate.json').write_text(json.dumps(summary,indent=2)+'\n','utf8')
 print(json.dumps(summary))
if __name__ == '__main__': main()
