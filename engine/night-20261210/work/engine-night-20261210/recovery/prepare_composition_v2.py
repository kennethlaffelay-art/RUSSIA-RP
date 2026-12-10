"""Derive a parameterized copy-only restorer; leave the historical proof intact."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
p=R/'combine_sources.py';raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='4a114235f5d728adb69dac98bb3482d7e06a2f71c562f9559fbc689f92effd93'
s=raw.decode('utf8');replacements={
 'import argparse,hashlib,importlib.util,json,uuid,zipfile':'import argparse,hashlib,importlib.util,json,re,uuid,zipfile',
 "NIGHT_SHA='6052265f8f0e16df842a2c4b1c7102e15d2b327522ed6f94cf3211dc51c76bbd'":"# The selected local checkpoint receipt is pinned in the output report.",
 "ap.add_argument('--mode',choices=('preflight','restore'),required=True);a=ap.parse_args()":"ap.add_argument('--mode',choices=('preflight','restore'),required=True);ap.add_argument('--checkpoint-id',required=True);a=ap.parse_args();assert re.fullmatch('[0-9a-f]{8}',a.checkpoint_id)\n receipts=list((N/'snapshots').glob('*-'+a.checkpoint_id+'.json'));assert len(receipts)==1;receipt=receipts[0];checkpoint=json.loads(receipt.read_bytes());assert checkpoint['secretCanaryPassed']and not checkpoint['actualGame'];NIGHT_SHA=checkpoint['sha256']",
 "night_zip=night_private/'engine-night-checkpoint-20261209T234026Z-59c53000.zip';assert sha_file(night_zip)==NIGHT_SHA":"night_zip=Path(checkpoint['plaintext']);assert night_zip.parent.resolve()==night_private.resolve()and night_zip.name.startswith('engine-night-checkpoint-')and night_zip.name.endswith('-'+a.checkpoint_id+'.zip')and night_zip.stat().st_size==checkpoint['bytes'];assert sha_file(night_zip)==NIGHT_SHA",
 "night_root=night_private/'restore-proof-59c53000'":"night_root=night_private/('restore-proof-'+a.checkpoint_id)",
 "assert len(meta['members'])==2450 and meta['collectorRevision']==2":"assert len(meta['members'])+1==checkpoint['members']and meta['collectorRevision']==2 and meta['secretCanaryPassed']and not meta['privateKeysIncluded']",
 "plan['work/engine-night-20261210/recovery/NIGHT-CHECKPOINT-59c53000.json']=night_manifest":"plan['work/engine-night-20261210/recovery/NIGHT-CHECKPOINT-'+a.checkpoint_id+'.json']=night_manifest",
 "'nightMembers':2451":"'nightMembers':checkpoint['members']",
 "for p in(Path(__file__),helper,previous,guard)":"for p in(Path(__file__),helper,previous,guard,receipt)",
 "R/'composed-members-59c53000.json'":"R/('composed-members-'+a.checkpoint_id+'.json')",
 "R/('composition-'+a.mode+'-59c53000.json')":"R/('composition-'+a.mode+'-'+a.checkpoint_id+'.json')",
}
for before,after in replacements.items():
 assert s.count(before)==1,(before,s.count(before));s=s.replace(before,after)
target=R/'combine_checkpoint.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'composition-v2-derivation.json').write_text(json.dumps({'schema':'rrp-copy-only-composition-helper-v2','parentSHA256':hashlib.sha256(raw).hexdigest(),'derivedSHA256':hashlib.sha256(target.read_bytes()).hexdigest(),'replacements':len(replacements),'historicalProofChanged':False,'singleArchiveLimitsChanged':False,'newWorkspaceOnly':True},indent=2)+'\n')
