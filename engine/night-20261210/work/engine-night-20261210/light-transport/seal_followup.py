from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 proof=R/'component-proof.json';assert sha(proof.read_bytes())=='a19b831d53485925c4f2c6a07794f13bf9d4242645813d76452199a3e3937778'
 document=R/'FOLLOWUP-CONTRACT.md';data=document.read_bytes();out=R/'followup-contract.json';assert not out.exists()
 result={'schema':'rrp-owned-light-transport-contract-clarification-v1','componentProofSHA256':sha(proof.read_bytes()),'document':{'name':document.name,'bytes':len(data),'sha256':sha(data)},'sourceSHA256':sha(Path(__file__).read_bytes()),'runtimeChanged':False,'testsRerun':False,'scope':'Documentation only: deferred intent retention, consumer-local ACK versus producer join, processOne-only ordered integration.'}
 out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'receiptSHA256':sha(out.read_bytes()),'documentSHA256':sha(data)}))
if __name__=='__main__':main()
