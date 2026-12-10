"""Additional metadata/index/budget boundaries; original property proof retained."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
s=importlib.util.spec_from_file_location('mesh_properties_RO_types',R/'test_properties.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert len(sys.argv)==2;build=Path(sys.argv[1]).resolve();m=json.loads(build.read_bytes());assert m['status']=='passed';artifact=m['artifacts']['Windows'];assert sha((W/artifact['path']).read_bytes())==artifact['sha256'];lib=C.CDLL(str(W/artifact['path']));U=C.c_uint64;P=C.c_void_p;lib.Compute.argtypes=[P,U,U,U,U,P,U,U,U,C.c_uint32,U,U,U,C.POINTER(p.Result)];lib.Compute.restype=None;data=struct.pack('<fff',-1,2,-3);position=C.create_string_buffer(data);index=C.create_string_buffer(struct.pack('<III',0,0,0));cases=[]
 def run(label,**kw):
  values={'pl':12,'po':0,'ps':12,'pc':1,'il':12,'io':0,'ic':3,'mode':2,'first':0,'count':3,'budget':2**20};values.update(kw);out=p.Result();lib.Compute(position,values['pl'],values['po'],values['ps'],values['pc'],index,values['il'],values['io'],values['ic'],values['mode'],values['first'],values['count'],values['budget'],C.byref(out));assert bytes(out)==bytes(88),(label,out.accepted);cases.append({'name':label,'metadata':values,'all88OutputBytesZero':True})
 for mode in(1,2):
  width=2 if mode==1 else 4
  for field,value in(('io',2**64-1),('ic',2**64-1),('il',64*1024**2+1),('il',0),('first',2**64-1),('count',2**64-1),('io',12-width+1),('ic',12//width+1),('first',3)):
   run(f'index-{mode}-{field}-{value}',mode=mode,**{field:value})
 # Null index with valid shape rejects without reading it.
 null=p.Result();lib.Compute(position,12,0,12,1,None,12,0,3,2,0,3,2**20,C.byref(null));assert bytes(null)==bytes(88)
 # count1 never reads stride1; a huge unused stride is valid without arithmetic wrap.
 single=p.Result();lib.Compute(position,12,0,2**64-1,1,None,0,0,0,0,0,1,1,C.byref(single));assert single.accepted==1 and p.vector(single.localAbs)==[1,2,3]
 # Inclusive explicit budget boundary, repeat one indexed vertex 2^20 times.
 count=2**20;indices=bytes(count*2);buffer=C.create_string_buffer(indices);maximum=p.Result();lib.Compute(position,12,0,12,1,buffer,len(indices),0,count,1,0,count,count,C.byref(maximum));assert maximum.accepted==1 and maximum.count==count and p.vector(maximum.minimum)==[-1,2,-3]
 h=hashlib.sha256(b'RRP-MB1\0'+struct.pack('<IQ',1,count));row=struct.pack('<Q',0)+data
 for _ in range(count):h.update(row)
 assert bytes(maximum.digest).hex()==h.hexdigest()
 # Smaller explicit compute budget rejects identical otherwise valid data.
 below=p.Result();lib.Compute(position,12,0,12,1,buffer,len(indices),0,count,1,0,count,count-1,C.byref(below));assert bytes(below)==bytes(88)
 pins=dict(m['sourceBinding']);pins[build.relative_to(W).as_posix()]=sha(build.read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes());pins[(R/'test_properties.py').relative_to(W).as_posix()]=sha((R/'test_properties.py').read_bytes());assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'owned-static-mesh-bounds-index-budget-edges-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'artifact':artifact,'rejectedIndexMetadata':cases,'nullIndexAllZero':True,'unusedHugeSingleVertexStrideAcceptedWithoutWrap':True,'maximumAcceptedReferences':count,'maximumReferenceSHA256':h.hexdigest(),'sameInputLowerBudgetRejectedAllZero':True,'allocationsInPrimitive':0,'actualGame':False,'GLOrADBCalls':0,'performanceOrFPSMeasured':False,'scope':'Bounded actual host calls and independent hashlib; malformed metadata rejected before reads. Pointer readability/ownership remain caller prerequisites.'};target=R/'edge-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'indexRejections':len(cases),'maxReferences':count}))
if __name__=='__main__':main()
