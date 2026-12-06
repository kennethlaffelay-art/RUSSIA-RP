"""Keep the proven Android source offsets/assets when layering the offline graphics plan."""
import copy, hashlib, json, pathlib, re, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
WS=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf8')
def main():
    offline=json.loads((ROOT/'assets-audit/hd-source-plan.json').read_text('utf8'))
    target=json.loads((ROOT/'assets-audit/hd-target-manifest.json').read_text('utf8'))
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.0.4.apk') as apk:
        plan=json.loads(apk.read('assets/unified/source-plan.json'))
        original={row['path']:row for row in plan['files']}
        assert len(original)==313 and 'stockEntries' in plan
        rows=[]
        for row in offline['files']:
            old=original[row['path']]
            if row['recipe']['source']=='graphics_pack':
                assert (old['path'],old['sha256'],old['size'])==tuple(row['recipe']['base'][k] for k in ('path','sha256','size'))
                new=copy.deepcopy(row);new['recipe']['base']=copy.deepcopy(old)
            else:
                assert (old['sha256'],old['size'])==(row['sha256'],row['size'])
                new=copy.deepcopy(old)
            rows.append(new)
        plan['files']=rows
        plan['sources']['graphicsPack']=offline['sources']['graphicsPack']
        plan['graphicsLayerRevision']=1
        checks=[]
        def verify(value):
            if isinstance(value,dict):
                if 'androidAsset' in value:
                    member='assets/'+value['androidAsset'];data=apk.read(member)
                    assert len(data)==value['size'] and sha(data)==value['sha256'],member
                    checks.append(member)
                source=value.get('source')
                if source in ('apk','legacy_defaults'):
                    assert 'androidAsset' in value
                if source=='ws14_patch':assert 'androidAsset' in value['patch']
                for v in value.values():verify(v)
            elif isinstance(value,list):
                for v in value:verify(v)
        verify(plan['files'])
    raw=encoded(plan);target['sourceManifestSHA256']=sha(raw)
    final=encoded(target);pin=sha(final)
    assets=ROOT/'project/src/main/assets/unified'
    (assets/'source-plan.json').write_bytes(raw)
    (assets/'target-manifest.json').write_bytes(final)
    gate=ROOT/'project/src/main/java/com/russiarp/unified/CacheGate.java'
    source=gate.read_text('utf8')
    source,n=re.subn(r'private static final String PIN = "[0-9a-f]{64}";',f'private static final String PIN = "{pin}";',source)
    assert n==1;gate.write_text(source,encoding='utf8')
    report={'sourcePlanSHA256':sha(raw),'targetManifestSHA256':pin,'files':len(rows),'androidAssetReferencesVerified':len(checks),'stockEntriesRetained':len(plan['stockEntries']),'graphicsFiles':sum(r['recipe']['source']=='graphics_pack' for r in rows)}
    (ROOT/'assets-audit/android-plan-verification.json').write_bytes(encoded(report))
    print(json.dumps(report))
if __name__=='__main__':main()
