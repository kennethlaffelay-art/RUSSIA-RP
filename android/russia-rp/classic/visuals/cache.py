"""Extend Classic 9's offline graphics chains from the actual stock and winter cache endpoints."""
import hashlib
import io
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sys
from radar import symbols
from road_map import particle_edits, radar_edits

PREFIX = 'assets/graphics64/'
SOURCES = ['texdb/gta3/gta3.' + ext for ext in ('txt','dxt.dat','dxt.tmb','dxt.toc')] + ['models/particle.txd']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ranges(data, delta):
    offset = 8 if delta.startswith(b'RRG2\0\0\0\0') else 0
    magic, size, count = struct.unpack_from('>4sQI', delta, offset)
    assert magic == b'WS14' and size == len(data)
    offset += 16
    result = bytearray(data)
    for _ in range(count):
        pos, n = struct.unpack_from('>QI',delta,offset)
        offset += 12
        assert pos + n <= size and offset + n <= len(delta)
        result[pos:pos+n] = delta[offset:offset+n]
        offset += n
    assert offset == len(delta)
    return result


def materialize(apk, row, data):
    name, source, size, dest, newsize, method, payload = row[:7]
    assert digest(data) == source and len(data) == int(size)
    delta = apk.read(PREFIX + payload)
    if method == 'F':
        data = delta
    elif method == 'P':
        data = ranges(data,delta)
    elif method == 'B':
        magic, length, count = struct.unpack_from('>4sQI',delta)
        assert magic == b'HDR2' and length == len(data) and len(delta) == 16+48*count
        out = io.BytesIO()
        previous = 0
        for pos, old, new, key in struct.iter_unpack('>QII32s',delta[16:]):
            assert previous <= pos <= pos+old <= length
            out.write(data[previous:pos])
            tile = apk.read(PREFIX+'tiles/'+key.hex())
            assert len(tile) == new and digest(tile) == key.hex()
            out.write(tile)
            previous = pos+old
        out.write(data[previous:])
        data = out.getvalue()
    else:
        raise ValueError(method)
    assert len(data) == int(newsize) and digest(data) == dest, name
    return data


def installed(apk, rows, files, name, read_stock):
    data = read_stock(name)
    if digest(data) != files[name][0]:
        defaults = 'assets/weik-defaults/'+name
        data = apk.read(defaults) if defaults in apk.namelist() else ranges(data,apk.read(defaults+'.patch'))
    assert digest(data) == files[name][0], name
    for _ in range(7):
        current = digest(data)
        transition = next((r for r in rows if r[0] == name and r[1] == current
                           and (len(r) == 7 or r[7] == files[name[:-3]+'dat'][0])),None)
        if not transition:
            return data
        data = materialize(apk,transition,data)
    raise ValueError('Graphics chain exceeds the client limit: '+name)


def build(base, stock, output, read_stock=None):
    assets = output/'assets/graphics64'
    assets.mkdir(parents=True, exist_ok=True)
    if read_stock is None:
        read_stock = lambda name: (stock/name).read_bytes()
    with ZipFile(base) as apk:
        index = apk.read(PREFIX+'index.tsv').decode().splitlines()
        rows = [r.split('\t') for r in index]
        extra = {}
        report = []
        for variant, manifest in [('stock','assets/classic/weik-stock.json'),('winter','assets/json/weik-cache.json')]:
            with TemporaryDirectory(dir=output) as tmp:
                root = Path(tmp)
                files = json.loads(apk.read(manifest))['files']
                for name in SOURCES:
                    p = root/name
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(installed(apk,rows,files,name,read_stock))
                prefix = 'texdb/txd/txd.'
                bank = installed(apk,rows,files,prefix+'dxt.dat',read_stock)
                thumbs = installed(apk,rows,files,prefix+'dxt.tmb',read_stock)
                icons = symbols(bank,thumbs,read_stock(prefix+'txt'),read_stock(prefix+'dxt.toc'))
                for name,data,edits in (*radar_edits(root),particle_edits(root),*icons):
                    source = digest(data)
                    patch = bytearray(b'RRG2\0\0\0\0' + struct.pack('>4sQI',b'WS14',len(data),len(edits)))
                    for pos, value in sorted(edits):
                        patch.extend(struct.pack('>QI',pos,len(value)))
                        patch.extend(value)
                    result = digest(ranges(data,patch))
                    assert source != result
                    asset = 'classic9-'+digest(patch)[:24]+'.bin'
                    (assets/asset).write_bytes(patch)
                    row = '\t'.join(map(str,(name,source,len(data),result,len(data),'P',asset)))
                    assert extra.setdefault((name,source),row) == row
                    report.append(dict(variant=variant,path=name,source=source,result=result))
        (assets/'index.tsv').write_text('\n'.join(index+list(extra.values()))+'\n')
        (output/'cache-checks.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))
