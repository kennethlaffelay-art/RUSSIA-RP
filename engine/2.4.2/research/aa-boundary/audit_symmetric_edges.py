"""Independent local-neighbourhood counterexamples for the released AA path.
This is research only; it never edits a shader or APK and claims no phone result.
"""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parent;OLD=R.parents[2]/'engine-upgrade-20261208'

def smooth(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3.-2.*t)

def sample(image,x,y):
 h=len(image);w=len(image[0]);x=max(0.,min(w-1.,x));y=max(0.,min(h-1.,y))
 i=int(math.floor(x));j=int(math.floor(y));tx=x-i;ty=y-j
 return sum(image[min(h-1,j+dy)][min(w-1,i+dx)]*(tx if dx else 1-tx)*(ty if dy else 1-ty)for dx in(0,1)for dy in(0,1))

def current(image,x,y):
 center=sample(image,x,y);a=sample(image,x-1,y+1);b=sample(image,x+1,y+1);c=sample(image,x-1,y-1);d=sample(image,x+1,y-1)
 lo=min(center,a,b,c,d);hi=max(center,a,b,c,d);ran=hi-lo
 if ran<max(.035,hi*.10):return center,False,True
 dx=-((a+b)-(c+d));dy=(a+c)-(b+d);reduce=max((a+b+c+d)*(.25*.125),.0078125)
 denom=min(abs(dx),abs(dy))+reduce;dx=max(-8.,min(8.,dx/denom));dy=max(-8.,min(8.,dy/denom))
 A=.5*(sample(image,x-dx/6,y-dy/6)+sample(image,x+dx/6,y+dy/6))
 B=.5*A+.25*(sample(image,x-dx/2,y-dy/2)+sample(image,x+dx/2,y+dy/2))
 f=A if B<lo or B>hi else B
 strength=.68*(1-.65*smooth(.55,.95,ran));return center+(f-center)*strength,dx==0. and dy==0.,False

def main():
 source=OLD/'native/shaders.h';text=source.read_text('utf8')
 for token in('vec2 dir=vec2(-((a+b)-(c+d)),(a+c)-(b+d));','float reduce=max((a+b+c+d)*(0.25*0.125),0.0078125);'):
  assert token in text,'Released AA source differs'
 fixtures={
  'diagonal-one-pixel-line':[[float(x==y)for x in range(9)]for y in range(9)],
  'alternating-checkerboard':[[float((x+y)%2==0)for x in range(9)]for y in range(9)],
  'isolated-one-pixel-dot':[[float(x==4 and y==4)for x in range(9)]for y in range(9)],
  'flat-field':[[.5 for x in range(9)]for y in range(9)]}
 rows=[]
 for name,image in fixtures.items():
  value,zero,early=current(image,4,4);before=image[4][4]
  assert value==before,name
  if name in('diagonal-one-pixel-line','isolated-one-pixel-dot'):assert zero and not early,name
  else:assert early,name
  rows.append({'name':name,'centerBefore':before,'centerAfter':value,'zeroDirectionAfterContrastGate':zero,'diagonalContrastGateRejected':early})
 report={'schema':'rrp-aa-symmetric-neighbourhood-research-v1','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'passed':True,'scope':'Double precision CPU evaluation of exact released AA formula on synthetic local patterns.','observations':rows,'runtimeModified':False,'candidateEnabled':False,'limits':['No GPU or Game execution.','This proves a local symmetric-case limitation, not universal image-quality loss.','A stronger subpixel filter can also soften HUD glyphs because the released capture contains native HUD.','World-only AA requires the independently leased native world/HUD boundary before it can be enabled safely.']}
 (R/'symmetric-edge-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'fixtures':len(rows),'counterexamples':3,'candidateEnabled':False}))
if __name__=='__main__':main()
