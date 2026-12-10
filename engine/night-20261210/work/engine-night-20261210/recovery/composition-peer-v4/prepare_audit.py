"""NEW exact Night4 RO auditor; old layer/auditor bytes remain unchanged."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;source=R.parent/'composition-peer-v3/audit_composition_v3.py';s=source.read_text();sha=lambda b:hashlib.sha256(b).hexdigest()
rules=[('Parent246+Night3','Parent246+Night4'),('edf189a2','c66b3818'),("SCRIPT=N/'recovery/combine_checkpoint.py'","SCRIPT=N/'recovery/combine_checkpoint_v5.py'"),('3b2360a43a55da4ef907155eb44718366f98c39b713417ed5502f68ebe677007','f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'),('fddbe5d568ce0475de0ab5181e2769a5112223880e11e3b8b80be6d403fb0e12','2bad328d223837336f0f5ca056b4e17cd2821ecb8354d0634f70f5075810a918'),("expected_sources={SCRIPT:'bcd243e77f5406c8acc8c4a2b27f8d5b3a161b125d20ebedfc0d163921506cbe'","expected_sources={SCRIPT:'b210585d2dcab0d7b34155ec79bbfc271ca513568fde03ce372c27c55a845313'"),('engine-night-checkpoint-20261210T003205Z-','engine-night-checkpoint-20261210T012006Z-'),("len(night_meta['members'])==2979","len(night_meta['members'])==3422 and night_meta['collectorRevision']==4"),('len(listed)==5128','len(listed)==5571'),('==184483333<=','==217146356<='),('rrp-two-layer-composition-independent-peer-v3','rrp-two-layer-composition-independent-peer-v4'),('helper-schema-diff-v3.txt','helper-schema-diff-v4.txt'),('Only the exact Parent2464364+Night3checkpoint3b23/edf189a2 snapshot pair. Work created after its00:32UTC capture is not implied to be included.','Exact Parent2464364+Night4f7e3/c66b3818 snapshot pair. Post-snapshot composerV5 and this final audit are separate recovery closing-tail tooling, not implicitly in the01:20 archive.'),("assert recreated.encode()==SCRIPT.read_bytes()","assert recreated.encode()==(N/'recovery/combine_checkpoint.py').read_bytes()"),("derivation_meta['derivedSHA256']==file_hash(SCRIPT)[0]","derivation_meta['derivedSHA256']==file_hash(N/'recovery/combine_checkpoint.py')[0]")]
scope_rule=next(x for x in rules if x[0].startswith('Only the exact '));rules.remove(scope_rule);rules.insert(0,scope_rule)
for before,after in rules:assert before in s,before;s=s.replace(before,after)
before="assert len(overlaps)==909 and changes==[{'path':CHANGE,'priorSHA256':OLD_CHANGE,'nightSHA256':NEW_CHANGE,'role':'late246-delta-after-published-source-archive'}]"
after="""logName='work/engine-night-20261210/android-lab/emulator.stdout.log';oldLog='9b52dfaa29e5230279fd5782c6a0e90db778e405625e8a636e75036c0df6c785';newLog='8c0db2144395d83871a7c9e4aa25250e0c07a079f98d6c25a6f08a7badfef62b'
  assert len(overlaps)==909 and changes==[{'path':logName,'priorSHA256':oldLog,'nightSHA256':newLog,'role':'new-laboratory-and-night-stage'},{'path':CHANGE,'priorSHA256':OLD_CHANGE,'nightSHA256':NEW_CHANGE,'role':'late246-delta-after-published-source-archive'}]
"""
assert before in s;s=s.replace(before,after)
before="for row in deps:assert actual[row['originWorkspacePath']]['sha256']==row['sha256']and actual[row['originWorkspacePath']]['bytes']==row['bytes']"
after="""currentAliasPins=0;historicalAliases=[]
  for row in deps:
   name=row['originWorkspacePath']
   if name!=logName:assert actual[name]['sha256']==row['sha256']and actual[name]['bytes']==row['bytes'];currentAliasPins+=1;continue
   assert row['sha256']==oldLog and row['bytes']==13772 and row['sourceKind']=='deduplicated-blob'and row['bundledPath']=='recovery-dependencies/objects/'+oldLog+'.txt';historical=PREFIX+row['bundledPath'];assert actual[historical]['sha256']==oldLog and actual[historical]['bytes']==13772 and actual[name]['sha256']==newLog and actual[name]['bytes']==15214;historicalAliases.append({'origin':name,'historicalBundled':historical,'oldSHA256':oldLog,'oldBytes':13772,'newSHA256':newLog,'newBytes':15214})
  assert currentAliasPins==2029 and len(historicalAliases)==1 and logName not in {x['path']for x in required}and logName not in json.loads(GUARD.read_bytes())['sourceBinding']
"""
assert before in s;s=s.replace(before,after)
before='dependencyAliasesVerified=2030,';after='dependencyCurrentOriginPinsVerified=2029,historicalDependencyBodiesVerified=2030,historicalDiagnosticAliasBindings=historicalAliases,';assert before in s;s=s.replace(before,after)
needle="  for p,pin in expected_sources.items():assert file_hash(p)[0]==pin\n  report.update(";assert s.count(needle)==1
extra="""  extra_manifest=json.loads(fs(destination/'work/engine-night-20261210/recovery/evidence-external-dependencies-v2.json').read_bytes());extra_rows=extra_manifest['files'];assert len(extra_rows)==48 and sum(x['bytes']for x in extra_rows)==7558313
  for row in extra_rows:assert actual[row['path']]['sha256']==row['sha256']and actual[row['path']]['bytes']==row['bytes']
  inventory_name='work/engine-night-20261210/recovery/next-evidence-dependency-inventory.json';inventory=json.loads(fs(destination/inventory_name).read_bytes());assert actual[inventory_name]['sha256']==extra_manifest['sourceInventorySHA256']and inventory['completedProofs']==22 and inventory['uniqueDirectWorkspacePins']==1852
  completedPins={}
  def collect(value):
   if isinstance(value,dict):
    binding=value.get('sourceBinding')
    if isinstance(binding,dict):
     for name,pin in binding.items():
      if isinstance(name,str)and name.startswith('work/')and isinstance(pin,str)and len(pin)==64:
       if name in completedPins:assert completedPins[name]==pin
       completedPins[name]=pin
    for item in value.values():collect(item)
   elif isinstance(value,list):
    for item in value:collect(item)
  for row in inventory['sourceProofs']:
   assert actual[row['path']]['sha256']==row['sha256'];collect(json.loads(fs(destination/row['path']).read_bytes()))
  assert len(completedPins)==1852
  for name,pin in completedPins.items():assert actual[name]['sha256']==pin
  chainPath=R/'collector-chain-peer.json';chain=json.loads(chainPath.read_bytes());assert chain['status']=='passed-literal-derivation-and48-archive-dependencies'and chain['Night4PlainArchiveSHA256']==NIGHT_SHA
  for name,pin in chain['sourceBinding'].items():assert file_hash(W/name)[0]==pin
  parentV4=N/'recovery/combine_checkpoint_v4.py';deriveV5=N/'recovery/prepare_composition_v5.py';tree=ast.parse(deriveV5.read_text());beforeRules=[];afterRules=[]
  for node in tree.body:
   if isinstance(node,ast.Assign):
    for target in node.targets:
     if isinstance(target,ast.Name)and target.id in('before','after'):
      (beforeRules if target.id=='before'else afterRules).append(ast.literal_eval(node.value))
  assert len(beforeRules)==len(afterRules)==2;rebuilt=parentV4.read_text()
  for before,after in zip(beforeRules,afterRules):assert rebuilt.count(before)==1;rebuilt=rebuilt.replace(before,after)
  assert rebuilt.replace('rrp-two-source-layer-composition-v1','rrp-two-source-layer-composition-v2').encode()==SCRIPT.read_bytes()
  expected_sources.update({parentV4:file_hash(parentV4)[0],deriveV5:file_hash(deriveV5)[0],chainPath:file_hash(chainPath)[0],N/'recovery/composition-v5-derivation.json':file_hash(N/'recovery/composition-v5-derivation.json')[0]})
  report['final48ExtraDependenciesVerifiedAtOriginalRestoredPaths']=48;report['all22CompletedProofsRecursiveSourcePinsRestored']=1852;report['exactV5SingleDiagnosticAliasDerivationVerified']=True;report['postSnapshotRecoveryToolingNeedsSeparateClosingTail']=[SCRIPT.relative_to(W).as_posix(),deriveV5.relative_to(W).as_posix(),Path(__file__).relative_to(W).as_posix()]
"""
s=s.replace(needle,extra+needle)
before="[Path(__file__),SCRIPT,COMPOSE,MEMBERS,OLD_REVIEW,GUARD,old_script,generator,derivation,W/'work/engine-skin-20261210/restore_sources.py']";assert before in s;s=s.replace(before,"[Path(__file__),SCRIPT,COMPOSE,MEMBERS,OLD_REVIEW,GUARD,old_script,generator,derivation,parentV4,deriveV5,chainPath,N/'recovery/composition-v5-derivation.json',W/'work/engine-skin-20261210/restore_sources.py']")
target=R/'audit_composition_v4.py';assert not target.exists();target.write_text(s);(R/'auditor-derivation.json').write_text(json.dumps({'parentPath':str(source),'parentSHA256':sha(source.read_bytes()),'derivedSHA256':sha(target.read_bytes()),'rules':rules,'oldProofsModified':False,'additionalChecks':'Strict exact two overlaps,2029currentorigin+1historicalbundledlog,48extras,1852recursivepins/22proofs,V5literalderivation,closingtail externaltool scope.'},indent=2)+'\n')
