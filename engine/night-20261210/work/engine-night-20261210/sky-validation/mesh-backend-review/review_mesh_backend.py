"""Independent immutable byte/layout/range/backend Android saved-evidence peer."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,math,re,struct,subprocess,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'mesh-backend-lab';D=A/'android';OUT=D/'result-d9ed8e349ffe'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={};states={}
 def pin(path,expected=None,size=None):
  path=path.resolve();assert path.is_relative_to(W);key=path.relative_to(W).as_posix();st=path.stat();state=(st.st_size,st.st_mtime_ns,st.st_ctime_ns)
  if key in pins:assert states[key]==state;h=pins[key]
  else:
   obj=hashlib.sha256()
   with path.open('rb')as f:
    for block in iter(lambda:f.read(1024**2),b''):obj.update(block)
   h=obj.hexdigest();pins[key]=h;states[key]=state
  assert expected is None or h==expected,(key,h,expected);assert size is None or st.st_size==size;return h
 def read(path,expected=None):pin(path,expected);assert path.stat().st_size<5*1024**2;return path.read_bytes()
 def load(path,expected=None):return json.loads(read(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith(('work/','outputs/'))and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 final=load(A/'mesh-backend-proof.json','2e033dcb142fc20048c750fdd18fc5f6d1881e1fb783d09cde120a83ea1e1c76');bindings(final)
 selfproof=load(A/'self-proof.json','5b99bd863e69ffd5c31ef128dca2d28dffcf417680d2a241efc24af2d4500b58');bindings(selfproof)
 execution=load(OUT/'execution-receipt.json','ca89b7b9662c0560c32c8f32f93fe8c90ecb0b9a9d55e5570450d1f2ee196e15');bindings(execution)
 build=load(D/'build-report.json','b6fd1515efc0a2dc7e7f0517ba7cb509fc0cba469d774e08d1652b7d8c39c8f6');bindings(build)
 binary=read(W/build['artifact']['path'],'c495a7a6088e8e9e42618feb1dd624a463ea8b00ce1bd95ffca5ea3a905ad1d7');assert len(binary)==1364464 and binary[:4]==b'\x7fELF'and execution['fixture']==build['artifact']
 raw=read(OUT/'stdout.txt',execution['rawStdoutSHA256']);actual=load(OUT/'report.json',execution['actualReportSHA256']);assert [json.loads(line)for line in raw.splitlines()if line.startswith(b'{')]==[actual];assert read(OUT/'stderr.txt',execution['rawStderrSHA256'])==b''
 assert execution['status']=='passed'and execution['exitCode']==0 and actual['passed']and actual['failures']==[]
 assert(actual['checks'],actual['producerChecks'],actual['producerFailures'],actual['producerFirstFailure'])==(13523,487,0,0)
 canonical=load(OUT/'canonical246-inputs-before-after.json',execution['canonical246InputsReceiptSHA256']);bindings(canonical);assert len(canonical['sourceBinding'])==1278 and canonical['unchanged']
 assert read(OUT/'packages-before.txt')==read(OUT/'packages-after.txt')and len(read(OUT/'packages-before.txt').splitlines())==4
 for label in ('before','after'):
  s=execution['packages'+label.title()];dump=read(OUT/f'main-package-{label}.txt',s['packageDumpSHA256']);assert re.search(rb'User\s+0:.*\bstopped=true\b',dump)and s['mainPIDEmpty']and s['mainStopped']
 assert execution['packagesBefore']['mainPathSHA256']==execution['packagesAfter']['mainPathSHA256']and execution['AVDConfigurationUnchanged']and execution['remoteSHA256VerifiedBeforeAfter']
 assert execution['serial']=='emulator-5610'and execution['adbPort']==5062 and execution['AVDName']=='RussiaEngineEvening20261208'and re.fullmatch('/data/local/tmp/rrp-night-mesh-backend-q01a2324a-[a-f0-9]{32}',execution['remoteOwnedDirectory'])
 for flag in ('AndroidPackageInstalled','ActivityStarted','InstalledMainClientAPKOrPrivateDataRead','User5580Touched','agentChangedAdbdRoot','actualGame','nativeGameQueueIntegrationProven','physicalGPU','actualRendererRasterCertificateProducer','rangeCertificateProducerImplemented'):assert not execution[flag]
 assert execution['controlledOwnedGeometryBoundsProducer']and actual['allGLOnConsumerThread']and actual['twoNativeThreads']and actual['producerThreadClosed']and actual['ownedContextClosed']
 cpu=load(A/'build/r-0711c921/report.json','597aecab4fea087b132daf9838218e05b047a7f9a1b076ad6722c1913a27a30d');bindings(cpu);vm=load(A/'build/r-0711c921/native-vm.json','d8671dc87119e84df4fbbba533f9bf0520d5cde6d612384f303f0ef1b5d17c32');bindings(vm)
 assert cpu['status']==vm['status']=='passed'and cpu['deterministic']['checks']==645 and cpu['deterministic']['returnCode']==cpu['deterministic']['failures']==0
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  item=cpu['artifacts'][abi];body=read(W/item['path'],item['sha256']);assert body[:4]==b'\x7fELF'and body[4]==cl and struct.unpack_from('<H',body,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/item['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
  if abi in vm['ABIs']:row=vm['ABIs'][abi];assert row['checks']==645 and row.get('returnCode',row.get('actualReturnCode'))==row['failures']==0 and row['externalCallStubs']==[]and not row['actualAndroidProcess']
 prepared=read(A/'prepared_mesh.h','f80b161750d3f69a01baff6f5484e401e1be5f1ca6dafaf84bcaaed4f2a36560').decode();fixtureheader=read(A/'mesh_fixtures.h').decode();fixtures=load(A/'mesh-fixtures.json');assert len(fixtures['rows'])==4
 arrays={name:bytes(int(v)for v in body.split(','))for name,body in re.findall(r'unsigned char (mesh\d[vi])\[\]=\{([^}]+)\}',fixtureheader)}
 canonicalbytes=arrays['mesh0v'];layoutrows=[]
 for f in fixtures['rows']:
  n=f['id'];vb=arrays[f'mesh{n}v'];ib=arrays.get(f'mesh{n}i',b'');assert len(vb)==f['vertexBytes']and len(ib)==f['indexBytes']and sha(vb)==f['wholeVertexSHA256']and(sha(ib)if ib else None)==f['wholeIndexSHA256']
  fields=[];positions=[]
  for j in range(3):
   fields.append(vb[f['positionOffset']+j*f['stride']:f['positionOffset']+j*f['stride']+12]+vb[f['colorOffset']+j*f['stride']:f['colorOffset']+j*f['stride']+16]+vb[f['uvOffset']+j*f['stride']:f['uvOffset']+j*f['stride']+8]);positions.append(vb[f['positionOffset']+j*f['stride']:f['positionOffset']+j*f['stride']+12])
  assert b''.join(fields)==canonicalbytes
  indices=list(range(3))if not f['mode']else[struct.unpack_from('<H'if f['mode']==1 else'<I',ib,f['indexOffset']+j*(2 if f['mode']==1 else 4))[0]for j in range(3)];assert indices==[0,1,2]
  semantic=b'RRP-MB1\0'+struct.pack('<IQ',int(f['mode']!=0),3)+b''.join(struct.pack('<Q',i)+positions[i]for i in indices);assert sha(semantic)==f['semanticSHA256']
  xyz=np.frombuffer(b''.join(positions),'<f4').reshape(3,3);assert np.abs(xyz).max(axis=0).tolist()==f['localAbs']
  expected='{mesh'+str(n)+'v,'+','.join(str(f[k])for k in('vertexBytes','positionOffset','stride','colorOffset','uvOffset'))+','+(f'mesh{n}i'if ib else'nullptr')+','+','.join(str(f[k])for k in('indexBytes','indexOffset','indexCount','mode'))+','+','.join('"'+(f[k]or'')+'"'for k in('semanticSHA256','wholeVertexSHA256','wholeIndexSHA256'))+'},';assert expected in fixtureheader
  layoutrows.append({'id':n,'allPositionColorUVBytesExactCanonical':True,'orderedReferencedVertices':[0,1,2],'semanticSHA256IndependentlyRecomputed':sha(semantic),'wholeVertexSHA256':sha(vb),'wholeIndexSHA256':sha(ib)if ib else None})
 # Frozen prior independent math applies only after exact table/source/geometry
 # equivalence; no new raw GPU pixel array is fabricated.
 previous=N/'light-transport-v7/android';priorpeer=load(N/'sky-validation/v7-backend-review/android-peer.json','da118bbd986904a32dad54fe67495ffc03b91f567f2c8a56fdfc918a5ec7e28a')
 assert read(D/'target-oracles.json')==read(previous/'target-oracles.json')and read(D/'helper-bounds.json')==read(previous/'helper-bounds.json')and read(D/'embedded_sources.h')==read(previous/'embedded_sources.h')
 shaderstrings=re.findall(r'R"RRPCONSUMER\((.*?)\)RRPCONSUMER"',read(D/'embedded_sources.h').decode(),re.S);assert len(shaderstrings)==48 and all(x.encode()in binary for x in shaderstrings)
 own=N/'sky-validation/v7-review/independent_all_relative_oracle.py';namespace={'np':np,'math':math};exec(compile(read(own),str(own),'exec'),namespace);policy=load(N/'light-transport-v7/source-policy.json');oracles=load(D/'target-oracles.json');maxref=0.
 for row in oracles['rows']:
  p=policy['profiles'][row['source']-1];t,_=namespace['independent_oracle'](row['case'],p['quality'],p['flags']);nt,_=namespace['independent_oracle']({**row['case'],'tag':0},p['quality'],p['flags']);maxref=max(maxref,float(np.max(np.abs(t-row['candidateExpectedHistoricalDouble']))),float(np.max(np.abs(nt-row['nativeExpectedHistoricalDouble']))))
 assert maxref<2e-8
 body=read(D/'fixture_body.inc').decode();history=load(D/'history-v1/history.json');assert 'never executed'in history['scope']
 for member in history['members']:pin(D/'history-v1'/member['path'],member['sha256'],member['bytes'])
 guard='if(!token(extensions,"GL_OES_element_index_uint")){glDeleteTextures(1,&texture);glDeleteBuffers(1,&vbo);eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);return 3;}'
 assert body.count(guard)==1 and body.replace(guard,'')==read(D/'history-v1/fixture_body.inc').decode()and body.index(guard)<body.index('Harness h(vbo,texture)')
 for token in ('vb.data==f.vertex&&vb.size==f.vertexBytes','glBufferData(GL_ARRAY_BUFFER,vb.size,vb.data','ib.data==f.index&&ib.size==f.indexBytes','glBufferData(GL_ELEMENT_ARRAY_BUFFER,ib.size,ib.data','allThreeFullDigestsAndComputedBoundsBoundToDraw','preparedMeshes[meshIndex].forDraw(geometry)','knownOriginal.originalOnly=true;knownOriginal.meshIndex=0','quarantinedNewMeshNoCandidateGLUploadDrawOrReadback','<<binding.sourceId','worker.close();'):assert token in body,token
 assert 'if(!prepared.ready()){++quarantinedNewMeshes;return false;}'in body and body.index('if(!prepared.ready())')<body.index('glGenBuffers(1,&meshVBO[index])')
 assert 'p.vertexCount!=3||d.count!=3'in prepared and 'mesh::compute(p,i,d,3)'in prepared and 'x>4096'in prepared and 'if(!ready_)return {}'in prepared
 events=actual['events'];owned=[e for e in events if e['kind']=='owned'];original=[e for e in events if e['kind']=='original'];assert len(owned)==65 and len(original)==29
 assert sum(e['newUniformCalls']for e in owned)==535 and actual['uniformUploads']==actual['cacheWrites']==540==535+3+2
 assert sum(e['newUniformCalls']==0 for e in owned)==17==actual['cacheZeroWriteDraws']==actual['zeroWrite48ReadbackChecks']
 assert sum(e['zero48']for e in owned)==33==actual['zero48NativeExactDraws']and all(e['alphaExact']for e in owned)and actual['wholeImageAlphaExactDraws']==65
 assert actual['nativeRGBAExactComparisons']==62==33+29 and actual['draws']==159==65*2+29 and actual['uniformFloatReadbackComparisons']==3120==65*48
 assert actual['computedBoundsDraws']==65 and actual['candidateBufferUploads']==6 and actual['computedMeshFixtures']==4 and actual['quarantinedNewMeshes']==actual['quarantineOriginalsSeparateValidGeometry']==6
 assert actual['bindCalls']==68==65+actual['cacheFallbackRoutes']and actual['cacheFallbackRoutes']==3 and actual['bindFailures']==1 and actual['unsafeRangeOriginalRoutes']==15 and actual['staleCameraOriginalRoutes']==0
 assert 'for(unsigned meshIndex=0;meshIndex<4;meshIndex++){send(1001' in body
 assert actual['actualGLVersion']=='OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'and not actual['actualEGLContextLossTested']and not actual['actualGame']
 pin(Path(__file__));
 for name,state in states.items():st=(W/name).stat();assert(st.st_size,st.st_mtime_ns,st.st_ctime_ns)==state
 result={'schema':'owned-computed-mesh-v7-backend-independent-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-controlled-owned-triangle-software-Android-OFF','blockersForStatedScope':[],'sourceBinding':pins,'finalAuthorProofPinsRehashed':len(final['sourceBinding']),'finalAuthorArtifactsRehashed':len(final['artifactBinding']),'layouts':layoutrows,'immutablePositionColorUVBytesEquivalentAcrossAllLayouts':True,'threeLayoutAlternativesActualGPUShaderPolicy':1,'canonicalLayoutActualGPUShaderPolicies':12,'notExecuted12By4ShaderLayoutMatrix':True,'independentOracleTablesRecomputed':96,'maxIndependentOracleDifferenceByte':maxref,'frozen645HostAndEachARMVMSourceBound':True,'threeABIsUndefinedImportsIndependentlyChecked':0,'actualConsumerChecksSourceBound':13523,'actualProducerChecksSourceBound':487,'sourceBoundComputedDigestDraws':65,'sourceBound48LaneReadbacks':3120,'ownedEventDrawsRecounted':65,'zeroWriteEventDrawsRecounted':17,'readyEventUniformWritesRecounted':535,'partialWritesBeforeOriginal':5,'actualTotalUniformWritesRecounted':540,'zero48WholeRGBAPairComparisonsSourceBound':33,'originalNativeBaselineRoutesWithoutSecondImageComparison':29,'quarantineOriginalRoutesUsingSeparateValidA':6,'rawAggregateNativeCounterPreserved':62,'actualDrawsRecounted':159,'candidateBuffersSourceBoundActualUploads':6,'rejectedNewMeshesNoCandidateGL':6,'canonical246PinsRehashed':1278,'compiledOnlyV1HistoryPreservedUnexecuted':True,'onlyStartupUintCapabilityGuardAddedBeforeActualExecution':True,'perDrawMeshMappingSourceBoundNotPersistedLedger':True,'actualDriver':actual['renderer'],'actualGLVersion':actual['actualGLVersion'],'sourceBoundActualMaxRGBErrorByte':actual['V7MaxCPUOracleRGBErrorByte'],'runtimeEnabled':False,'GLExecutedByPeer':False,'ADBUsedByPeer':False,'actualGame':False,'physicalGPU':False,'limits':['Four physical layouts represent one canonical static triangle. CPUposition/color/UV bytes,orderedreferences,fullsemantic SHA andwhole-storage hashes independently match. Alternativelayouts are actually drawn with source1; canonical layout0 covers12sources. No executed12×4matrix is claimed.','Same retained immutableCPU pointers/lengths feed GLBufferData and queriedbufferextents. Runtimeassertions establish controlledAPI byteprovenance,not cryptographicGPUmemoryattestation or arbitraryGame/nativebufferownership.','Computed localAbs/full32digest/revision bind allthree range/bounds/raster records on65admitted draws through source-bound assertions. Raw events preserve draw/source/program/writecount,but not meshIndex/fullperdrawgeometry; no independent savedgeometryledger is claimed.','Identical96CPUtarget tables,four helperbounds and48shaderstages reuse priorindependentqualification after exactbyteequivalence.65actualGPUerror/readback/fullimage assertions are source-bound; perdrawRGBA/uniformarrays are not persisted for a secondrawGPUmeasurement.','Historical62counter splits33pairedownedzero48/nativeRGBA checks and29singleoriginalbaseline renders. Sixoriginals followbadNEWspanquarantine and use separatelyvalidatedoriginalA; rejectedcandidate performsnoGLupload/draw/readback,whileoriginal performsitsownnative readback.','Readywrites535pluspartial3+2=540. Originalevent0writes is callback-only,not rollback. Failed/interruptedcandidates neverdraw and repair14objects beforelaterdraw.','PreparedMesh is a restricted3vertex/3referenceimmutableview,not ownership enforcement. Caller keepsactuallyreadablebytes alive/immutable untilupload/drawusersfinish. No animatedskin,deformation,baseVertex,compressedformat,generaltopology or generalrendererresourcecapture.','Nativeproducer/contextthreads andcorrectedWorker initialization are source-bound. Synchronouspostedjobs are not new200kconcurrencystress/TSAN. Contextepochs change withoutactualEGLloss.','1278file/config/four-package/stopped/PID beforeafter guards are observations,not continuouslifecycletracing/private-data read. No APKinstall,Activity/Game hook orphysicaldeviceexecution.','No live raster/helper/materialerrorproducer,nativeGamequeuecompatibility,timing,FPS,thermal,battery orbandwidth claim.']}
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins),'maxOracleDifference':maxref}))
if __name__=='__main__':main()
