"""Bounded raw RGBA8 comparison, no image editing/GPU or provenance inference."""
from pathlib import Path
import argparse,hashlib,json,math
ROOT=Path(__file__).resolve().parent
MAX_PIXELS=512*512
def compare(expected,actual,width,height,rgb_tolerance=2,alpha_exact=True):
 if type(width)is not int or type(height)is not int or width<=0 or height<=0 or not width*height<=MAX_PIXELS:raise ValueError('Bounded dimensions required')
 if len(expected)!=len(actual)or len(expected)!=width*height*4:raise ValueError('RGBA8 byte count differs')
 if not 0<=rgb_tolerance<=255:raise ValueError('Invalid byte tolerance')
 errors=[abs(expected[i]-actual[i])for i in range(len(expected))if i%4!=3];alpha=sum(expected[i]!=actual[i]for i in range(3,len(expected),4));ordered=sorted(errors)
 return {'passed':max(errors)<=rgb_tolerance and(not alpha_exact or alpha==0),'pixels':width*height,'maximumRGBByteError':max(errors),'meanRGBByteError':sum(errors)/len(errors),'p99RGBByteError':ordered[min(len(ordered)-1,math.ceil(.99*len(ordered))-1)],'alphaMismatchPixels':alpha,'differentRGBComponents':sum(e!=0 for e in errors),'RGBToleranceBytes':rgb_tolerance,'alphaExactRequired':alpha_exact}
def read_raw(p,count):
 if not p.is_file()or p.is_symlink()or p.stat().st_size!=count or count>MAX_PIXELS*4:raise ValueError('Input size/path differs')
 with p.open('rb')as f:raw=f.read(count+1)
 if len(raw)!=count:raise ValueError('Input raced')
 return raw
def main():
 p=argparse.ArgumentParser();p.add_argument('--expected',type=Path,required=True);p.add_argument('--actual',type=Path,required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--rgb-tolerance',type=int,default=2);p.add_argument('--allow-alpha-error',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args();count=a.width*a.height*4
 before=read_raw(a.expected,count);after=read_raw(a.actual,count);result={'schema':'rrp-lab-raw-RGBA8-comparison-v1',**compare(before,after,a.width,a.height,a.rgb_tolerance,not a.allow_alpha_error),'expectedSHA256':hashlib.sha256(before).hexdigest(),'actualSHA256':hashlib.sha256(after).hexdigest(),'GPUExecutionProvenByThisHelper':False,'actualGame':False,'limits':['Raw bytes only. Caller must separately establish CPU/driver/source provenance, coordinate orientation and color encoding. A passed byte comparison is not proof of GPU execution.']}
 text=json.dumps(result,indent=2)+'\n'
 if a.report:
  target=a.report.resolve()
  if not target.is_relative_to(ROOT.resolve())or target.exists():raise ValueError('Choose a new report under reference/')
  target.write_text(text,'utf8')
 print(text,end='')
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
