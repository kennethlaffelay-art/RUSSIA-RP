"""Keep first host result and derive the identical oracle for V2 only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'test_skin_gpu.py';raw=parent.read_bytes();s=raw.decode()
 for a,b,n in(('candidate-extraction.json','candidate-v2-extraction.json',1),('skin-normal-gpu.json','skin-normal-gpu-v2.json',1),('rrp-skinned-bone-normal-independent-host-gpu-v1','rrp-skinned-bone-normal-v2-independent-host-gpu-v1',1)):
  assert s.count(a)==n;s=s.replace(a,b)
 p=R/'test_skin_gpu_v2.py';assert not p.exists();p.write_bytes(s.encode());receipt=R/'v2-gpu-derivation.json';assert not receipt.exists();receipt.write_text(json.dumps({'schema':'rrp-skin-v2-identical-gpu-oracle-derivation-v1','parentSHA256':sha(raw),'outputSHA256':sha(p.read_bytes()),'thresholdsChanged':False,'casesChanged':False},indent=2)+'\n')
if __name__=='__main__':main()
