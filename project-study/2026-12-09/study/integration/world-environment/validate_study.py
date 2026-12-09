"""Read-only cross-report/pin check. Does not rebuild or run project code.
Only this script's JSON result is written; source/native inputs are hashed.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
def load(name):return json.loads((OUT/name).read_text('utf8'))
def digest(path):
 h=hashlib.sha256();n=0
 with path.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b);n+=len(b)
 return n,h.hexdigest()
def main():
 checks=[]
 def check(name,value):
  checks.append({'name':name,'passed':bool(value)})
  assert value,name
 allow=load('PUBLIC-ALLOWLIST-v1.json')
 for row in allow['files']:check('frozen_preseal/'+row['name'],digest(OUT/row['name'])==(row['bytes'],row['sha256']))
 inv=load('native-inventory.json')
 for row in inv['libraries']:check('native_pin/'+row['APKMember'],digest(WS/row['path'])==(row['bytes'],row['sha256']))
 source=load('source-schedule.json')['compileUnit'];check('selected_Pawn700',digest(WS/source['path'])==(source['bytes'],source['sha256']))
 consumer=load('native-consumers-arm64.json');tool=consumer['tool'];check('trusted_host_static_disassembler',digest(Path(tool['path']))==(tool['bytes'],tool['sha256']))
 wanted={'RPC_WorldTime':94,'RPC_SetTimeEx':29,'RPC_Weather':152}
 for row in inv['libraries']:
  if row['APKMember'].endswith('/libmultiplayer.so'):
   ids={x['name']:x['initialU32FromPinnedELFData'] for x in row['symbols'] if x['name'] in wanted}
   check('ordinary_RPC_identifiers/'+row['APKMember'],ids==wanted)
 rpc=load('rpc-contract.json');check('ordinary_RPC_arm64_fields',[(x['RPC'],x['bitReadWidths']) for x in rpc['RPCs']]==[(94,[8]),(29,[8,8]),(152,[8])])
 thumb=load('thumb-read-widths.json');check('ordinary_RPC_Thumb_read_widths',thumb['allAssertionsPassed'] and [len(x['ordinaryReadBitsCalls']) for x in thumb['functions']]==[1,2,1] and all(x['bits']==8 and x['rightAligned'] for row in thumb['functions'] for x in row['ordinaryReadBitsCalls']))
 pairs=load('registration-reference.json')['functions'][0]['ordinaryRPCRegistrationPairs'];check('ordinary_registration_arguments',set(x['RPCIdentifierSymbol'] for x in pairs)==set(wanted) and all(x['argumentPairObservedAtIndirectCall'] for x in pairs))
 clock=load('clock-output-types.json');check('defensive_independent_output_types',len(clock['outputs'])==2 and all(x['outputStoreWidthsBytes']==[4,4] and not x['nativeExecuted'] for x in clock['outputs']) and not clock['callerOperandsIncluded'] and not clock['mismatchFixtureCreated'] and not clock['nativeGetterCalled'])
 model=load('valid-codec-model.json');check('valid_only_own_codec_model',len(model['cases'])==30 and all(x['passed'] for x in model['cases']) and not model['nativeOrNetworkExecuted'])
 sky=load('sky-clock-recipe.json');check('valid_only_own_sky_math_model',sky['validTimeModelChecks']['cases']==1440 and sky['validTimeModelChecks']['indexAlways0To3'] and sky['validTimeModelChecks']['coefficientAlways0To1'] and not sky['validTimeModelChecks']['nativeFunctionExecuted'])
 refs=load('SOURCES.json');check('primary_reference_metadata',len(refs['sources'])==6 and all('/684317e485f1fc50b1a2fecd4e258dcaf96d3aec/' in x['pinnedURL'] and len(x['gitBlobSHA'])==40 for x in refs['sources']) and refs['languageReference']['gitBlobSHA']=='f29beac8b21b6607e913874bb7c2b4c0e2638fdb')
 facts=load('FACTS.json');check('fact_boundaries_present',len(facts['facts'])==26 and all(x.get('notProven') and x.get('evidence') for x in facts['facts']))
 for fact in facts['facts']:
  for evidence in fact['evidence']:
   filename,_,fragment=evidence.partition('#');path=(OUT/filename).resolve();assert path.is_file(),fact['id']
   if fragment:
    value=json.loads(path.read_text('utf8'))
    for token in fragment.lstrip('/').split('/'):
     token=token.replace('~1','/').replace('~0','~');value=value[int(token)] if isinstance(value,list) else value[token]
 check('fact_evidence_paths_and_JSON_pointers',True)
 skyTables=load('sky-tables-and-process.json');check('sky_tables_current_target_stem_projection',len(skyTables['initialPointerTables'])==3 and all(len(x['slots'])==4 and all(len(row['sourcePlanStemCandidates'])==1 and not row['loaderResolutionProven'] for row in x['slots']) for x in skyTables['initialPointerTables']))
 timecycle=load('timecycle-current-inputs.json');check('current_small_timecycle_inputs',timecycle['contentStatistics']['dataRows']==184 and timecycle['contentStatistics']['tokensPerDataRow']==52 and timecycle['contentStatistics']['allTokensFiniteNumeric'] and timecycle['contentStatistics']['bothTargetPathsByteIdentical'])
 check('same_Game_only_historical_colour_fixture_projection',len(timecycle['nativeFieldProjection'])==2 and all(x['sameGameMemberAsHistoricalFixture'] and len(x['selectedColourFields'])==12 and not x['fixtureReplayedNow'] and not x['fullObjectLayoutQualified'] for x in timecycle['nativeFieldProjection']))
 check('clock_control_caller_excluded_from_consumers',not any(x['symbol']=='_Z11ToggleClockP13RPCParameters' for x in consumer['functions']))
 for p in OUT.glob('*.json'):json.loads(p.read_text('utf8'))
 check('owned_JSON_parse',True)
 result={'schema':'rrp-world-environment-readonly-integrity-check-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'PASS_STATIC_INTEGRITY_ONLY','checks':checks,'allPassed':all(x['passed'] for x in checks),'counts':{'checks':len(checks),'frozenPresealFiles':len(allow['files']),'nativePinsFreshlyHashed':4,'sourcePinsFreshlyHashed':1,'primaryReferences':7,'APIReferences':6,'languageReferences':1,'factRows':26,'validCodecModelCases':30,'validSkyMathModelCases':1440,'correctInt32BufferModelCases':4},'limits':['Hashes and report consistency only; no source/native execution, rebuild, Game/VM/network/SQL/FTP or production writes.','A PASS here does not establish runtime binding, running AMX/phone installation, interpolation or rendered frame correctness.','This check does not discover vulnerabilities or replay malformed/legacy input; detailed defensive caller information is excluded.']}
 (OUT/'integrity-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'status':result['status'],'checks':len(checks),'allPassed':result['allPassed'],'nativeOrGameExecuted':False}))
if __name__=='__main__':main()
