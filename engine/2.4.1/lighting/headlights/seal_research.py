from pathlib import Path
import datetime,hashlib,json
ROOT=Path(__file__).resolve().parent
def main():
 files={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.rglob('*')if p.is_file()and p.name!='headlight-research-seal.json'}
 proof=json.loads((ROOT/'actual-native-abi-verification.json').read_text('utf8'));assert proof['passed']and not proof['hooksInstalled']
 doc={'schema':'rrp-headlight-research-seal-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'research-only-no-hooks',
  'sourceSHA256':files,'actualTypedNativeABIProbePassed':True,'nativeCasesPerABI':5,'productionLocalLightsAdded':False,'nativeHooksInstalled':False,
  'producerConsumerFrameMappingProven':False,'existingAmbientDoubleContributionExcluded':False,'newPointOrSpotLightsClaimPermitted':False}
 (ROOT/'headlight-research-seal.json').write_text(json.dumps(doc,indent=2)+'\n')
 print(json.dumps({k:v for k,v in doc.items()if k!='sourceSHA256'}))
if __name__=='__main__':main()
