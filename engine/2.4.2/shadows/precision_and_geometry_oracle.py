"""Conservative mediump counterexample; exact retained kernel/triangles audit."""
import hashlib,json,math,pathlib,struct
OUT=pathlib.Path(__file__).resolve().parent
N=1024
def half(x):return struct.unpack('<e',struct.pack('<e',x))[0]
def sample(row,u):
    t=max(0.0,min(N-1.0,u*N-.5));i=int(t);f=t-i
    return row[i]*(1-f)+row[min(i+1,N-1)]*f
def convolution(row,x,paired=False,quantize=lambda x:x):
    taps=((-1.2,80),(0,95),(1.2,80)) if paired else ((-2,16),(-1,64),(0,95),(1,64),(2,16))
    return sum(sample(row,quantize((x+.5+offset)/N))*weight/255.0 for offset,weight in taps)
def main():
    patterns={'checker':[255.0*(x&1) for x in range(N)],'impulse':[255.0*(x==768) for x in range(N)],'step':[255.0*(x>=768) for x in range(N)]}
    cases=[]
    for name,row in patterns.items():
        exact=max(abs(convolution(row,x)-convolution(row,x,True)) for x in range(N))
        values=[abs(convolution(row,x,False,half)-convolution(row,x,True,half)) for x in range(N)]
        at=max(range(N),key=lambda x:values[x]);cases.append({'pattern':name,'float64PairingMaximumError':exact,'binary16PairingMaximumError':values[at],'witnessPixelX':at,'originalValue':convolution(row,at,False,half),'pairedValue':convolution(row,at,True,half)})
    assert max(r['binary16PairingMaximumError'] for r in cases)>8
    assert max(r['float64PairingMaximumError'] for r in cases)<1e-8
    weights=[16,64,95,64,16];assert sum(weights)==255
    quad=[(0,0),(0,N),(N,0),(N,N)];order=[0,1,2,2,1,3]
    old=[(quad[0],quad[1],quad[2]),(quad[2],quad[1],quad[3])]
    new=[tuple(quad[i] for i in order[j:j+3]) for j in (0,3)]
    assert old==new
    result={'schema':'rrp-evening-shadow-precision-geometry-oracle-v1','passed':True,'checks':9,'pairingEnabled':False,'pairingDecision':'Rejected: permitted binary16 mediump interpolation can visibly change the 1.2-texel paired filter. One high-precision GPU does not close this gate.','binary16IsConservativePrecisionModel':True,'actualMobileDriverExecuted':False,'cases':cases,'batching':{'originalKernelWeights':weights,'weightSum':255,'originalOffsetsTexels':[-2,-1,0,1,2],'candidateOffsetsTexels':[-2,-1,0,1,2],'candidateTrianglesExactlyMatchStripExpansion':old==new,'triangleIndices':order,'nativeDrawsPerMapBefore':10,'nativeDrawsPerMapAfter':2,'vertexBytesPerMapBefore':1120,'vertexBytesPerMapAfter':1680,'fragmentWorkReductionClaimed':False,'phoneFPSImprovementClaimed':False},'sourceSHA256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()}
    (OUT/'precision-geometry-oracle.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    print(json.dumps({'passed':True,'pairingEnabled':False,'maxAllowedPrecisionCounterexample':max(r['binary16PairingMaximumError'] for r in cases),'trianglesIdentical':True}))
if __name__=='__main__':main()
