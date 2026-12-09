"""Derive an OFF candidate from exact current normal adapter; no runtime edit."""
from pathlib import Path
from datetime import datetime,timezone
import difflib,hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
SKIN_HELPER=r'''
// Skin positions use row-vector Btl, so the local position matrix is its
// explicit ESSL100 transpose. Normalize matrix scales before composition.
// This solves only the constant-weight affine deformation at this vertex.
vec3 rrpN_SkinTransform(mat3 objectMatrix,mat3 boneRows,vec3 normal) {
    vec3 om=max(max(abs(objectMatrix[0]),abs(objectMatrix[1])),abs(objectMatrix[2]));
    vec3 bm=max(max(abs(boneRows[0]),abs(boneRows[1])),abs(boneRows[2]));
    float os=max(max(om.x,om.y),om.z),bs=max(max(bm.x,bm.y),bm.z);
    if(!(os>0.0&&bs>0.0))return rrpN_Transform(objectMatrix,normal*boneRows);
    mat3 b=boneRows/bs;
    mat3 bt=mat3(vec3(b[0].x,b[1].x,b[2].x),vec3(b[0].y,b[1].y,b[2].y),vec3(b[0].z,b[1].z,b[2].z));
    mat3 combined=(objectMatrix/os)*bt;
    vec3 mm=max(max(abs(combined[0]),abs(combined[1])),abs(combined[2]));
    float ms=max(max(mm.x,mm.y),mm.z);
    if(!(ms>0.0))return rrpN_Transform(objectMatrix,normal*boneRows);
    mat3 a=combined/ms;
    vec3 c0=cross(a[1],a[2]),c1=cross(a[2],a[0]),c2=cross(a[0],a[1]);
    float determinant=dot(a[0],c0);
    // Conservative dimensionless gate. Collapsed/unstable bone blends retain
    // the exact original finite legacy normal route, rather than a new guess.
    if(!(abs(determinant)>1.0e-6))return rrpN_Transform(objectMatrix,normal*boneRows);
    return (mat3(c0,c1,c2)*normal)*(determinant<0.0?-1.0:1.0);
}
'''
def main():
 old=P/'normal_math/normal_adapter.cpp';raw=old.read_bytes();assert sha(raw)=='8b584986be89736dc01aaaeb6cff9bb87cfa526ae798a09d15dc859ddbe2a1a4';s=raw.decode()
 anchor=')GLSL";';assert s.count(anchor)==1;s=s.replace(anchor,SKIN_HELPER+anchor)
 oldcall='vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));';newcall='vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);';assert s.count(oldcall)==1;s=s.replace(oldcall,newcall)
 out=R/'candidate';out.mkdir(exist_ok=False);target=out/'normal_adapter.cpp';target.write_bytes(s.encode());(out/'normal_adapter.h').write_bytes((P/'normal_math/normal_adapter.h').read_bytes())
 diff=''.join(difflib.unified_diff(raw.decode().splitlines(True),s.splitlines(True),fromfile='2.4.5/normal_math/normal_adapter.cpp',tofile='candidate/normal_adapter.cpp'));(out/'normal-adapter.diff').write_bytes(diff.encode())
 report={'schema':'rrp-skinned-normal-candidate-derivation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'parent':{'path':old.relative_to(W).as_posix(),'sha256':sha(raw)},'candidate':{'path':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'bytes':target.stat().st_size},'deriverSHA256':sha(Path(__file__).read_bytes()),'newUniforms':0,'newVaryings':0,'newHooks':0,'runtimeChanged':False,'GLExecuted':False,'shaderGate':'Dimensionless max-scale combined determinant magnitude>1e-6; else exact previous adapter call. Inputs assumed finite as in captured native pipeline.','limits':['Existing secondary76 known-baseline fingerprints must be explicitly regenerated for changed skinned shader pairs before integration.','Constant-weight local affine correction; spatial bone-weight derivatives are not included.','This candidate still requires driver/pixel/static/fallback/performance qualification.']}
 p=R/'candidate-derivation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'candidateSHA256':sha(target.read_bytes()),'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
