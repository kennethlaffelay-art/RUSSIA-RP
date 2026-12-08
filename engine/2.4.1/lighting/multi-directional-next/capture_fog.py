"""Reuse frozen capture setup, write only the new exact fog-family evidence here."""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parent
def main():
    original=ROOT.parent/'headlight-energy-research/capture_multi.py';source=original.read_text()
    marker='for flags in(0x2042,0x6042,0xe042,0x2062,0x6062,0xe062,0x20c2,0x60c2,0xe0c2,0x2142,0x6142,0xe142):'
    assert source.count(marker)==1;source=source.replace(marker,'for flags in(0x6442,0x6462,0xe442,0xe462):')
    ns={'__file__':str(ROOT/'capture_fog.py'),'__name__':'rrp_frozen_multi_fog_capture'};exec(compile(source,str(original)+'[new-fog-inputs]','exec'),ns);ns['main']()
    (ROOT/'fog-capture-input-pin.txt').write_text('frozen energy capture script SHA256 '+hashlib.sha256(original.read_bytes()).hexdigest()+'\n')
if __name__=='__main__':main()
