"""Valid-only numeric payload/cache model; not a packet sender or native fixture."""
from pathlib import Path
from datetime import datetime,timezone
import json
OUT=Path(__file__).resolve().parent
def model(kind,payload,state):
 next_state=dict(state);requests=[]
 if kind=='world':
  assert len(payload)==1 and 0<=payload[0]<=23
  next_state['hour']=payload[0]
 elif kind=='personal':
  assert len(payload)==2 and 0<=payload[0]<=23 and 0<=payload[1]<=59
  next_state['hour'],next_state['minute']=payload
  requests.append({'setter':'time','hour':payload[0],'minute':payload[1]})
 elif kind=='weather':
  assert len(payload)==1 and 0<=payload[0]<=22
  next_state['weather']=payload[0];requests.append({'setter':'weather','weather':payload[0]})
 return next_state,requests
def main():
 contract=json.loads((OUT/'rpc-contract.json').read_text('utf8'));assert len(contract['RPCs'])==3
 baseline={'hour':9,'minute':15,'weather':1};cases=[]
 for hour,minute in ((0,0),(23,59),(12,30),(8,45)):
  s,requests=model('personal',bytes((hour,minute)),baseline)
  assert s['hour']==hour and s['minute']==minute and len(requests)==1
  cases.append({'kind':'personal','hour':hour,'minute':minute,'passed':True})
 for hour in (0,12,23):
  s,requests=model('world',bytes((hour,)),baseline)
  assert s['hour']==hour and s['minute']==baseline['minute'] and not requests
  cases.append({'kind':'world','hour':hour,'priorMinutePreservedInModel':True,'passed':True})
 for weather in range(23):
  s,requests=model('weather',bytes((weather,)),baseline)
  assert s['weather']==weather and s['hour']==baseline['hour'] and len(requests)==1
  cases.append({'kind':'weather','weather':weather,'passed':True})
 result={'schema':'rrp-valid-numeric-RPC-cache-model-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'cases':cases,'passed':True,'nativeOrNetworkExecuted':False,'transportEnvelopeConstructed':False,
  'clockControlOrMismatchFixtureCreated':False,'outOfRangeWeatherExecuted':False,
  'limits':['30 cases check an ordinary valid numeric model derived from passive read-width/cache observations.',
    'This is not execution of RakNet/native handlers or a received packet capture, registration or Game rendering test.',
    'Requested Game setter events do not prove final interpolated weather/clock state; binding and scheduler remain separate.']}
 (OUT/'valid-codec-model.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'validCases':len(cases),'passed':True,'nativeOrNetworkExecuted':False}))
if __name__=='__main__':main()
