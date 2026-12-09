"""Preserve V2 validator and adapt only V3 logical manifest key selection."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'verify_host.py';raw=parent.read_bytes();assert sha(raw)=='162b1a7bbb313ff0ecc7ddba706ded0e2907f327a00f92eb3ac0e1e4b92f119d';s=raw.decode()
 anchor="  candidate=a.candidate_manifest.resolve();assert candidate.is_relative_to((W/'work/engine-night-20261210/sky').resolve());cm=json.loads(candidate.read_bytes());pins[candidate.relative_to(W).as_posix()]=sha(candidate.read_bytes())"
 assert s.count(anchor)==1;s=s.replace(anchor,anchor+";assert sha(candidate.read_bytes())=='665d6f15e69d9da0c49fd977eff4fe2d5b7e2ad2776a9d4edc534e81555df9f0'")
 anchor=" sky_vertex=shaders['sky.vertex.glsl'];base=shaders['sky-baseline.fragment.glsl'];enhanced=shaders['sky-atmosphere-v2.fragment.glsl'];cloud_vertex=shaders['cloud.vertex.glsl'];cloud_fragment=shaders['cloud-premult.fragment.glsl']"
 assert s.count(anchor)==1;s=s.replace(anchor," if a.variant=='v3':shaders['sky-atmosphere-v2.fragment.glsl']=shaders['sky-atmosphere-v3.fragment.glsl']\n"+anchor)
 out=R/'verify_host_v3.py';assert not out.exists();out.write_bytes(s.encode())
 report={'schema':'rrp-independent-host-v3-validator-derivation-v1','parentSHA256':sha(raw),'outputSHA256':sha(out.read_bytes()),'changes':['Verify exact root V3 manifest SHA256.','Map root new V3 source key to the same candidate entry; all cases, oracle math, draw setup and2.5byte thresholds unchanged.'],'GPUExecuted':False}
 p=R/'validator-v3-derivation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
