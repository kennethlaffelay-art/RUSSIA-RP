"""Independent fixed-endpoint pixel/control interpretation; no VM rerun."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,struct
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=R/'wrapper-probe-v2.json';d=json.loads(p.read_text('utf8'));assert d['status']=='passed'
 checks=[];observations=[]
 for abi,row in d['ABIs'].items():
  assert row['caseCount']==12
  for case in row['cases']:
   event=case['GL'];payload=bytes.fromhex(event['payloadHex'])
   if case['capabilityCase']in('DXT','DXT-preferred'):
    assert event['API']=='glCompressedTexImage2D'and event['sha256']==case['inputSHA256']and not case['inputBytesMutated']
    checks.append(abi+': '+case['capabilityCase']+' '+case['inputKind']+' compressed input identity')
   elif case['capabilityCase']=='RAW16':
    assert event['API']=='glTexImage2D'and len(payload)==32 and not case['inputBytesMutated']
    words=struct.unpack('<16H',payload);kind=case['inputKind'];fmt,typ=event['args'][2],event['args'][7]
    if kind=='opaque':assert fmt==0x1907 and typ==0x8363 and words==(0x7bef,)*16
    elif kind=='BC3-opaque':assert fmt==0x1908 and typ==0x8033 and words==(0x0f0f,)*16
    else:
     assert fmt==0x1908 and typ==0x8034 and all((v&1)==0 for v in words)
     observations.append({'abi':abi,'case':'transparent BC1A raw5551','alphaBitsAllZero':True,'nonzeroRGBUnderZeroAlpha':any(v>>1 for v in words),'RGBBlackNotClaimed':True})
    checks.append(abi+': RAW16 '+kind+' endpoint/alpha control')
   else:
    assert case['capabilityCase']=='ATC'and case['inputBytesMutated']
    if case['inputKind']=='onebit-alpha':
     assert event['args'][2]==0x8c92
     observations.append({'abi':abi,'case':'standalone BC1A ATC conversion','outputFormat':'ATC_RGB_AMD','alphaPreservationQualified':False,'notAClaimAboutActualRQConsumer':True})
 out={'schema':'rrp-morning-wrapper-fixed-controls-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed_with_explicit_pixel_scope_limits','reportSHA256':sha(p),'probeScriptSHA256':sha(R/'probe_format_wrapper.py'),'reviewScriptSHA256':sha(Path(__file__)),'checks':checks,'checkCount':len(checks),'observations':observations,'VMRerun':False,'GLDriverExecuted':False,'pixelQualityGloballyQualified':False,'limits':['The producer report passed branch/API dispatch assertions, not general texture or alpha correctness.','Fixed4x4 endpoint controls only; no spatially varying texture oracle or actual hardware decoder.','ATC source-buffer mutation belongs to this standalone wrapper. Actual queue copies/pointer branches and different consumer converters need separate proof.','The native RQ consumer can have a different capability priority and converter than this wrapper.','No Game, phone, real GPU capability detection or runtime hook activation claim.']}
 target=R/'wrapper-controls-review.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':out['status'],'checks':len(checks),'observations':len(observations)}))
if __name__=='__main__':main()
