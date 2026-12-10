"""Prepare immutable-byte CI bootstrap and a small source-only Git checkpoint."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
manifest=R/'inputs.json';helper=R/'verify_components_windows.py';m=json.loads(manifest.read_bytes());assert sha(manifest.read_bytes())=='b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840'
proof=json.loads((R/'local-proof-v2.json').read_bytes());assert proof['status']=='passed'and len(proof['projects'])==2 and all(a['byteIdentical']for p in proof['projects']for a in p['ABIs'].values())
workflow='''name: Independently rebuild renderer V7 and uniform cache on Windows
on:
  push:
    branches: [codex/engine-night-20261210]
    paths: [.github/workflows/verify-components-night.yml, engine/night-20261210/work/engine-night-20261210/cloud-native/verify_components_windows.py]
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: rrp-night-render-components
  cancel-in-progress: false
jobs:
  verify:
    if: github.ref == 'refs/heads/codex/engine-night-20261210'
    runs-on: windows-2022
    timeout-minutes: 15
    defaults:
      run:
        shell: pwsh
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          persist-credentials: false
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065
        with:
          python-version: '3.12'
      - name: Fetch and authenticate official Windows NDK r27d
        run: |
          $ErrorActionPreference = 'Stop'
          $componentStage = Join-Path $env:RUNNER_TEMP 'rrp-components-ndk'
          New-Item -ItemType Directory -Path $componentStage | Out-Null
          $componentArchive = Join-Path $componentStage 'ndk.zip'
          & curl.exe --fail --location --retry 2 --max-time 300 https://dl.google.com/android/repository/android-ndk-r27d-windows.zip --output $componentArchive
          if ($LASTEXITCODE -ne 0) { throw 'Official NDK download failed' }
          if ((Get-Item -LiteralPath $componentArchive).Length -ne 781506724) { throw 'NDK byte count differs' }
          if ((Get-FileHash -LiteralPath $componentArchive -Algorithm SHA1).Hash.ToLowerInvariant() -ne '56607cbccd3642d4a1991f6bb3114a00f884f426') { throw 'NDK primary SHA1 differs' }
          if ((Get-FileHash -LiteralPath $componentArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne '82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59') { throw 'NDK SHA256 differs' }
          Expand-Archive -LiteralPath $componentArchive -DestinationPath $componentStage
      - name: Read exact Git objects and compare all six native artifacts
        run: |
          $ErrorActionPreference = 'Stop'
          @'
          from pathlib import Path
          import hashlib,os,subprocess
          root=Path(os.environ['RUNNER_TEMP'])/'rrp-components-ndk'
          prefix='engine/night-20261210/work/engine-night-20261210/cloud-native/'
          for name,digest in [('verify_components_windows.py','@@HELPER@@'),('inputs.json','@@MANIFEST@@')]:
              raw=subprocess.check_output(['git','show',os.environ['GITHUB_SHA']+':'+prefix+name])
              assert 0<len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==digest
              with(root/name).open('xb')as f:f.write(raw)
          '@ | python -
          if ($LASTEXITCODE -ne 0) { throw 'Immutable Git bootstrap failed' }
          $componentStage = Join-Path $env:RUNNER_TEMP 'rrp-components-ndk'
          python (Join-Path $componentStage 'verify_components_windows.py') --manifest (Join-Path $componentStage 'inputs.json') --manifest-sha256 @@MANIFEST@@ --ndk (Join-Path $componentStage 'android-ndk-r27d') --archive (Join-Path $componentStage 'ndk.zip') --out (Join-Path $componentStage 'proof.json')
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
      - name: Preserve bounded cross-host proof
        if: always()
        uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: renderer-components-windows-${{ github.run_id }}
          path: ${{ runner.temp }}/rrp-components-ndk/proof.json
          if-no-files-found: warn
          retention-days: 14
'''
workflow=workflow.replace('@@HELPER@@',sha(helper.read_bytes())).replace('@@MANIFEST@@',sha(manifest.read_bytes()));wf=R/'verify-components-night.yml';assert not wf.exists();wf.write_text(workflow,encoding='utf8',newline='\n')
names={p for project in m['projects']for p in project['sourceBinding']};names.update(project['sourceBuildReport']['path']for project in m['projects']);names.update(p.relative_to(W).as_posix()for p in(manifest,helper,Path(__file__)))
files=[]
for name in sorted(names):
 p=W/name;data=p.read_bytes();assert 0<len(data)<=1024**2
 files.append({'path':'engine/night-20261210/'+name,'bytes':len(data),'sha256':sha(data),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),'encoding':'utf-8','content':data.decode('utf8')})
data=wf.read_bytes();files.append({'path':'.github/workflows/verify-components-night.yml','bytes':len(data),'sha256':sha(data),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),'encoding':'utf-8','content':data.decode('utf8')})
out=R/'source-minimal-public.json';assert not out.exists();out.write_text(json.dumps({'files':files},ensure_ascii=False),encoding='utf8');(R/'workflow-preparation.json').write_text(json.dumps({'schema':'rrp-night-components-CI-preparation-v1','helperSHA256':sha(helper.read_bytes()),'manifestSHA256':sha(manifest.read_bytes()),'workflowSHA256':sha(data),'sourceFiles':len(files),'payloadBytes':out.stat().st_size,'APKOrPrivateKeysIncluded':False},indent=2)+'\n');print(json.dumps({'files':len(files),'characters':len(out.read_text('utf8')),'payloadBytes':out.stat().st_size}))
