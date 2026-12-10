"""Add explicit authenticated input paths for portable source restoration."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;p=R/'combine_checkpoint_v5.py';raw=p.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(raw)=='b210585d2dcab0d7b34155ec79bbfc271ca513568fde03ce372c27c55a845313';s=raw.decode('utf8')
replacements={
 "ap.add_argument('--checkpoint-id',required=True);a=ap.parse_args()":"ap.add_argument('--checkpoint-id',required=True);ap.add_argument('--parent-zip',type=Path,required=True);ap.add_argument('--parent-extracted-root',type=Path,required=True);ap.add_argument('--night-zip',type=Path,required=True);ap.add_argument('--night-extracted-root',type=Path,required=True);a=ap.parse_args()",
 "parent_zip=Path(review['archive']['path']);assert sha_file(parent_zip)==PARENT_SHA":"parent_zip=a.parent_zip.resolve();assert parent_zip.is_file()and not a.parent_zip.is_symlink()and sha_file(parent_zip)==PARENT_SHA",
 "extracted=Path(review['extractedRoot']);stage=extracted/'work/engine-skin-20261210'":"extracted=a.parent_extracted_root.resolve();assert extracted.is_dir();stage=extracted/'work/engine-skin-20261210'",
 "night_zip=Path(checkpoint['plaintext']);assert night_zip.parent.resolve()==night_private.resolve()and night_zip.name.startswith('engine-night-checkpoint-')and night_zip.name.endswith('-'+a.checkpoint_id+'.zip')and night_zip.stat().st_size==checkpoint['bytes'];assert sha_file(night_zip)==NIGHT_SHA":"night_zip=a.night_zip.resolve();assert night_zip.is_file()and not a.night_zip.is_symlink()and night_zip.stat().st_size==checkpoint['bytes']and sha_file(night_zip)==NIGHT_SHA",
 "night_root=night_private/('restore-proof-'+a.checkpoint_id)":"night_root=a.night_extracted_root.resolve();assert night_root.is_dir()",
 "R/('composed-members-'+a.checkpoint_id+'.json')":"R/('composed-portable-members-'+a.checkpoint_id+'.json')",
 "R/('composition-'+a.mode+'-'+a.checkpoint_id+'.json')":"R/('composition-portable-'+a.mode+'-'+a.checkpoint_id+'.json')",
 "'mode':a.mode,":"'mode':a.mode,'explicitInputPaths':{'parentZIP':str(parent_zip),'parentExtractedRoot':str(extracted),'nightZIP':str(night_zip),'nightExtractedRoot':str(night_root)},",
}
for before,after in replacements.items():assert s.count(before)==1,(before,s.count(before));s=s.replace(before,after)
target=R/'combine_checkpoint_v6.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'composition-v6-derivation.json').write_text(json.dumps({'schema':'rrp-portable-input-composition-derivation-v1','parentHelperSHA256':sha(raw),'derivedHelperSHA256':sha(target.read_bytes()),'replacements':list(replacements),'hashOrRangeGuardsRelaxed':False,'overlayPolicyChanged':False,'payloadExecutionEnabled':False,'historicalPrivatePathsUsedAsInputs':False,'privateNewDestinationOnly':True},indent=2)+'\n')
print(json.dumps({'helperSHA256':sha(target.read_bytes()),'explicitAuthenticatedInputPaths':4,'overlayPolicyChanged':False}))
