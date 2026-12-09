"""Bounded readiness probe, no Activity, install, reboot or user-device access."""
import json,time
from pathlib import Path
import lab_common as lab
R=Path(__file__).resolve().parent
def main():
 process=json.loads((R/'process.json').read_bytes());assert process['serial']=='emulator-5610'and process['adbPort']==5062
 deadline=time.monotonic()+40
 while time.monotonic()<deadline:
  p=lab.adb('shell','getprop','sys.boot_completed',timeout=5,check=False)
  if p.returncode==0 and p.stdout.strip()==b'1':
   name=lab.adb('emu','avd','name').stdout.decode().splitlines()[0];assert name==process['AVDName'];print(json.dumps({'booted':True,'ownedAVD':name,'serial':process['serial']}));return
  time.sleep(2)
 raise RuntimeError('Owned boot is not ready yet; no reboot or user-device fallback')
if __name__=='__main__':main()
