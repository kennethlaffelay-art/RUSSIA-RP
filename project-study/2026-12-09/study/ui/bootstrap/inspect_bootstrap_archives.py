"""Read ZIP central-directory witnesses for script/path aliases; no payload copies."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
sources={'APK243':W/'outputs/RUSSIA-RP-2.4.3.apk',
         'stockWeik':W/'work/unified-launch-20261206/cache/downloads/Weik-090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b.zip'}
result={'schema':'rrp-bootstrap-archive-header-witnesses-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
        'method':'ZIP central directory only for large payloads; three stock payloads<=32KiB verified against actual target/source-plan JSON.',
        'sourceArchiveBodyRehashed':False,'deviceFilesInspected':False,'archives':{}}
needles=('main.scm','mainv1.scm','script.img','scriptv1.img','paths.img')
for source,p in sources.items():
    with zipfile.ZipFile(p)as z:
        hits=[]
        for info in z.infolist():
            if any(info.filename.lower().endswith('/'+n)for n in needles):
                hits.append({'member':info.filename,'bytes':info.file_size,'compressedBytes':info.compress_size,
                             'CRC32':f'{info.CRC:08x}','payloadSHA256Verified':False})
        result['archives'][source]={'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'headerWitnesses':hits}
        if source=='APK243':
            raw=z.read('assets/unified/target-manifest.json');rows=json.loads(raw)['files']
            plans={r['path']:r for r in json.loads(z.read('assets/unified/source-plan.json'))['files']}
            result['targetManifestSHA256']=hashlib.sha256(raw).hexdigest()
            result['targetAliasRows']=[r for r in rows if any(r['path'].lower().endswith('/'+n)for n in needles)]
        else:
            verified=[]
            for target in result['targetAliasRows']:
                logical=target['path'];recipe=plans[logical]['recipe'];assert recipe['source']=='stock'
                member='Weik/'+recipe['member'];assert target['size']<=32768
                data=z.read(member);digest=hashlib.sha256(data).hexdigest()
                assert len(data)==target['size'] and digest==target['sha256']
                witness={'logicalPath':logical,'member':member,'bytes':len(data),'sha256':digest,'actualPayloadVerified':True}
                if data[:4]==b'VER2':witness['IMGHeader']={'magic':'VER2','entryCount':int.from_bytes(data[4:8],'little')}
                verified.append(witness)
            result['smallAliasPayloadsVerifiedAgainstCurrentTarget']=verified
(OUT/'archive-header-witnesses.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print(json.dumps(result))
