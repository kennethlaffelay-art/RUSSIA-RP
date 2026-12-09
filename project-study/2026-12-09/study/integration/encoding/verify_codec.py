"""Finite host-Java codec fixture with independent Python byte expectations.
No APK/native loading, network, player data, server input, or production writes.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent; W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def mutf8(s):
 out=bytearray()
 units=s.encode('utf-16-be')
 for at in range(0,len(units),2):
  c=int.from_bytes(units[at:at+2],'big')
  if 0<c<128:out.append(c)
  elif c<2048:out.extend((0xc0|(c>>6),0x80|(c&63)))
  else:out.extend((0xe0|(c>>12),0x80|((c>>6)&63),0x80|(c&63)))
 return bytes(out)
def json_quote(s):
 return '"'+''.join('\\'+c if c in '\\"' else '\\u%04x'%ord(c) if ord(c)<32 else c for c in s)+'"'
def main():
 tool=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
 source=R/'UnicodeWireProbe.java'; dest=R/'toolchain';dest.mkdir(exist_ok=True)
 subprocess.run([tool['javac'],'-encoding','UTF-8','-d',str(dest),str(source)],check=True,capture_output=True,timeout=30)
 result=subprocess.run([tool['java'],'-cp',str(dest),'UnicodeWireProbe'],check=True,capture_output=True,text=True,encoding='utf8',timeout=15)
 d=json.loads(result.stdout)
 cases={'ascii':'RUSSIA RP','cyrillic':'Привет, ёж!','numero':'№ 15','euro':'50 €','nul':'A\0B','emoji':'🚗','quotes_controls':'a"b\\c\n\t'}
 checks=[]
 assert [r['name']for r in d['cases']]==list(cases)
 for r in d['cases']:
  s=cases[r['name']];j='{"text":'+json_quote(s)+'}'
  try:cp=s.encode('cp1251').hex()
  except UnicodeEncodeError:cp=None
  expected={'utf16Units':len(s.encode('utf-16-be'))//2,'codePoints':len(s),'utf8':s.encode().hex(),'modifiedUtf8':mutf8(s).hex(),'cp1251Strict':cp,'cp1251Default':s.encode('cp1251',errors='replace').hex(),'jsonUtf8':j.encode().hex(),'jsonModifiedUtf8':mutf8(j).hex()}
  assert all(r[k]==v for k,v in expected.items()),r['name']
  assert json.loads(j)['text']==s
  checks.append({'name':r['name'],'independentFields':len(expected),'passed':True,'rawUtf8EqualsModified':r['utf8']==r['modifiedUtf8'],'jsonUtf8EqualsModified':r['jsonUtf8']==r['jsonModifiedUtf8'],'strictCP1251Representable':cp is not None})
 proof=W/'work/full-donor-20261207/native/current-jni-rpc-action-dialog-proof.json'
 report={'schema':'rrp-direction-specific-codec-fixture-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'source':{'path':source.relative_to(W).as_posix(),'sha256':sha(source.read_bytes())},'verifierSHA256':sha(Path(__file__).read_bytes()),'nativeStaticReference':{'path':proof.relative_to(W).as_posix(),'sha256':sha(proof.read_bytes()),'historicalAPK':'2.2.0; MP bytes identical to pinned 2.4.3, DEX separately pinned by study/ui/source-provenance.json'},'javaTool':{'version':d['javaVersion'],'javaSHA256':sha(Path(tool['java']).read_bytes()),'javacSHA256':sha(Path(tool['javac']).read_bytes())},'checks':checks,'javaResults':d,'allPassed':True,'scope':{'executedHostJava':True,'executedActualJNI':False,'executedAndroidOrGame':False,'networkSent':False,'serverParserOrDatabaseTested':False,'jsonSerializer':'small fixture escaping controls/quotes/backslash; not Android/Gson serializer evidence','writeUTFPrefixRemoved':True,'note':'BMP Cyrillic has identical UTF8/ModifiedUTF8 bytes, not identical CP1251. NUL is escaped in fixture JSON; supplementary literal remains different.'}}
 (R/'codec-fixture-v1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'allPassed':True,'cases':len(checks),'independentFields':sum(x['independentFields']for x in checks),'actualJNIExecuted':False,'serverUnicodeRoundTripVerified':False}))
if __name__=='__main__':main()
