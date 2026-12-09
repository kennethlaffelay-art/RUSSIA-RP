"""Synthetic in-memory COL edge checks. No asset written, engine or plugin run."""
from pathlib import Path
import hashlib, importlib.util, json, struct, sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_col_static',OUT/'inspect_collisions.py')
col = importlib.util.module_from_spec(spec); spec.loader.exec_module(col)
def sha(b): return hashlib.sha256(b).hexdigest()
def fixture():
 bounds = struct.pack('<10f',-1,-1,-1,1,1,1,0,0,0,2)
 header = struct.pack('<HHHBxIIIIIII',0,0,1,0,0,0,0,0,116,134,0) + struct.pack('<III',0,0,0)
 vertices = struct.pack('<9h',0,0,0,128,0,0,0,128,0)
 face = struct.pack('<3H2B',0,1,2,42,255)
 body = bounds+header+vertices+face
 return struct.pack('<4sI22sH',b'COL3',len(body)+24,b'fixture',0)+body
def main():
 cases = []; base = fixture()
 def check(name,data,expected=None,headless=False):
  try:
   result = col.parse_col(data,allow_headless=headless)
   errors = result['structuralErrors']; exception = None
  except (ValueError,struct.error,UnicodeDecodeError) as ex: result = None; errors = []; exception = type(ex).__name__
  if expected == 'exception': ok = exception is not None
  elif expected: ok = expected in errors
  else: ok = result is not None and not errors
  assert ok,(name,errors,exception)
  assert result is None or result['runtimeQualified'] is False
  cases.append({'case':name,'passed':True,'expected':expected,'exceptionType':exception,'errors':errors,
                'fixtureSHA256':sha(data),'runtimeQualificationFalse':True})
 check('valid_COL3_static_layout',base)
 data = bytearray(base); struct.pack_into('<I',data,4,0); check('size_mismatch',data,'declared_size_mismatch')
 data = bytearray(base); struct.pack_into('<f',data,68,-1); check('negative_bound_radius',data,'negative_bound_radius')
 data = bytearray(base); struct.pack_into('<f',data,32,2); check('unordered_AABB',data,'unordered_bound_AABB')
 data = bytearray(base); struct.pack_into('<f',data,32,float('nan')); check('nonfinite_bounds',data,'nonfinite_bounds')
 data = bytearray(base); struct.pack_into('<I',data,100,0xffffffff); check('face_region_past_payload',data,'exception')
 data = bytearray(base); struct.pack_into('<H',data,138,65535); check('face_index_needs_unavailable_vertex',data,'exception')
 data = bytearray(base); struct.pack_into('<I',data,96,0); check('vertex_region_overlaps_header',data,'compressed_vertices_overlaps_header')
 data = bytearray(base); struct.pack_into('<H',data,30,594); check('COL_header_ID_is_not_a_runtime_registry_rule',data)
 data = bytearray(base); data[8:30] = b'other_name'.ljust(22,b'\0'); check('COL_name_change_is_not_an_automatic_DFF_ID_rule',data)
 headless = struct.pack('<10f',2,0,0,0,-1,-1,-1,1,1,1)+struct.pack('<5I',0,0,0,0,0)
 check('headless_candidate_only_when_explicitly_allowed',headless,headless=True)
 check('headless_not_silently_assumed_for_libraries',headless,'exception')
 data = headless[:40]+struct.pack('<I',100001); check('legacy_count_budget',data,'exception',headless=True)
 rows = col.col_library(base+b'\n'); assert len(rows)==2 and rows[-1]['recordKind']=='trailing_bytes'
 cases.append({'case':'nonrecord_trailer_kept_as_unqualified_metadata','passed':True,'runtimeQualificationFalse':True})
 result = {'schema':'rrp-static-COL-parser-edge-checks-v1','cases':cases,'passed':True,
           'GameOrNativeExecuted':False,'syntheticBytesWrittenToDisk':False}
 (OUT/'parser-edge-checks.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'cases':len(cases),'passed':True,'GameExecuted':False}))
if __name__ == '__main__': main()
