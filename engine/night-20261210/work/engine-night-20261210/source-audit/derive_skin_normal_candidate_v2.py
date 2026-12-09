"""Preserve V1 and avoid an ANGLE early-return HLSL dataflow warning."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
NEW=r'''// Skin positions use row-vector Btl, so the local position matrix is its
// explicit ESSL100 transpose. Normalize matrix scales before composition.
// This solves only the constant-weight affine deformation at this vertex.
vec3 rrpN_SkinTransform(mat3 objectMatrix,mat3 boneRows,vec3 normal) {
    vec3 result=vec3(0.0);
    bool corrected=false;
    vec3 om=max(max(abs(objectMatrix[0]),abs(objectMatrix[1])),abs(objectMatrix[2]));
    vec3 bm=max(max(abs(boneRows[0]),abs(boneRows[1])),abs(boneRows[2]));
    float os=max(max(om.x,om.y),om.z),bs=max(max(bm.x,bm.y),bm.z);
    if(os>0.0&&bs>0.0) {
        mat3 b=boneRows/bs;
        mat3 bt=mat3(vec3(b[0].x,b[1].x,b[2].x),vec3(b[0].y,b[1].y,b[2].y),vec3(b[0].z,b[1].z,b[2].z));
        mat3 combined=(objectMatrix/os)*bt;
        vec3 mm=max(max(abs(combined[0]),abs(combined[1])),abs(combined[2]));
        float ms=max(max(mm.x,mm.y),mm.z);
        if(ms>0.0) {
            mat3 a=combined/ms;
            vec3 c0=cross(a[1],a[2]),c1=cross(a[2],a[0]),c2=cross(a[0],a[1]);
            float determinant=dot(a[0],c0);
            // Conservative dimensionless gate for collapsed/unstable blends.
            if(abs(determinant)>1.0e-6) {
                result=(mat3(c0,c1,c2)*normal)*(determinant<0.0?-1.0:1.0);
                corrected=true;
            }
        }
    }
    // Keep the exact old normal route on a failed matrix gate. It executes
    // only on fallback, not as redundant work on every invertible vertex.
    if(!corrected)result=rrpN_Transform(objectMatrix,normal*boneRows);
    return result;
}
'''
def main():
 p=R/'candidate/normal_adapter.cpp';raw=p.read_bytes();assert sha(raw)=='8535a6a60d480be267b2b80385eb3a557495703264b7a246a097de01accdef82';s=raw.decode();start=s.index('// Skin positions use row-vector Btl');end=s.index(')GLSL";',start);s=s[:start]+NEW+s[end:]
 out=R/'candidate-v2';out.mkdir(exist_ok=False);dest=out/'normal_adapter.cpp';dest.write_bytes(s.encode());(out/'normal_adapter.h').write_bytes((R/'candidate/normal_adapter.h').read_bytes())
 report={'schema':'rrp-skinned-normal-candidate-v2-derivation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'parent':{'path':p.relative_to(W).as_posix(),'sha256':sha(raw)},'candidate':{'path':dest.relative_to(W).as_posix(),'sha256':sha(dest.read_bytes()),'bytes':dest.stat().st_size},'deriverSHA256':sha(Path(__file__).read_bytes()),'reason':'V1actualhostpassedbutANGLEHLSLwarnedaboutanearly-returnfunctionresult; V2explicitlyinitializesone result and returns once. Formula/gate/legacyfallbackunchanged.','runtimeChanged':False,'GLExecuted':False}
 p=R/'candidate-v2-derivation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'candidateSHA256':sha(dest.read_bytes()),'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
