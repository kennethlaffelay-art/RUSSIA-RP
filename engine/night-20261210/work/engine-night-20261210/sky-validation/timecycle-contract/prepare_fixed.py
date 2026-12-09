"""Correct only ARM32 fixture register-bank initialization; native code is immutable."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'verify_timecycle_file.py';raw=parent.read_bytes();assert sha(raw)=='d2e27c9289632ddf6b23479e3817d34b34839f07e3f7877a0bc0a3e0666ac6f9';s=raw.decode()
 old=" u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1);u.reg_write(reg(0),0)\n if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)";new=" if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)\n u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1);u.reg_write(reg(0),0)";old=old.replace('\n','\r\n');new=new.replace('\n','\r\n');assert s.count(old)==1;s=s.replace(old,new)
 old="  u.mem_write(COLOUR,b'\\xa5'*256);u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1)\n  if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)";new="  if bits==32:u.reg_write(a32.UC_ARM_REG_CPSR,0x30)\n  u.mem_write(COLOUR,b'\\xa5'*256);u.reg_write(SP,STACK);u.reg_write(LR,END if bits==64 else END|1)";old=old.replace('\n','\r\n');new=new.replace('\n','\r\n');assert s.count(old)==1;s=s.replace(old,new)
 out=R/'verify_timecycle_file_v2.py';assert not out.exists();out.write_bytes(s.encode());report={'schema':'rrp-native-palette-fixture-register-bank-correction-v1','parentSHA256':sha(raw),'outputSHA256':sha(out.read_bytes()),'changes':['Set ARM32 CPSR/User-Thumb mode BEFORE writing SP/LR, both Initialiseprefix and constructor calls.'],'evidence':'invalid-armeabi-v7a.json recorded SP0/LR0 at first instruction immediately after mode switch; no file/scanf call had occurred.','nativeBinaryChanged':False,'nativeCodePatched':False,'VMMapEnlarged':False,'stubOrAssertionChanged':False,'passedClaim':False};p=R/'fixture-correction.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
