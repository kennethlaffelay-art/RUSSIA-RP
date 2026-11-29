"""Update the compiled layouts in the known Classic 9 APK without reallocating resource IDs."""
import io
from pathlib import Path
import sys
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'branding'))
from android_xml import Doc

HERE = Path(__file__).resolve().parent
COLOR = 28
DIMENSION = 5
dp = lambda value: (value << 8) | 1


def image_with_trimmed_crest(apk):
    # logo_splash also contains the outer transparent margin used on the launch screen.
    with Image.open(io.BytesIO(apk.read('res/b7.webp'))) as splash:
        logo = splash.convert('RGBA').crop((70,16,521,576))
        bounds = logo.getchannel('A').getbbox()
        if not bounds: raise ValueError('Empty project crest')
        logo = logo.crop(bounds)
        logo.thumbnail((240,240),Image.Resampling.LANCZOS)
        stream = io.BytesIO()
        logo.save(stream,'WEBP',lossless=True)
        return stream.getvalue()


def replacements(apk):
    result = {'res/SJ.webp':(HERE/'res/drawable-nodpi/rrp_hud_moscow_x4.webp').read_bytes()}
    crest = image_with_trimmed_crest(apk)
    for path in ('res/lH.webp','res/k1.webp'):
        result[path] = crest
    html = apk.read('assets/russia/inventory.html').decode('utf-8')
    assert html.count('</style>') == 1 and 'rrp-inv://' in html
    result['assets/russia/inventory.html'] = html.replace('</style>',(HERE/'inventory.css').read_text()+'</style>').encode()
    def by_id(doc, rid):
        return next(e for e in doc.elements() if e.get('id')==rid)
    def size(e,w,h):
        e.set('layout_width',DIMENSION,dp(w))
        e.set('layout_height',DIMENSION,dp(h))
    hud = Doc(apk.read('res/NW.xml'))
    size(by_id(hud,0x7f09012e),116,29)
    size(by_id(hud,0x7f090124),0,0)
    result['res/NW.xml']=hud.encode()
    monitor=Doc(apk.read('res/bz.xml'))
    crest_views=[e for e in monitor.elements() if any(e.get(k)==0x7f07009a for k in ['src','background'])]
    assert len(crest_views)==1
    old=crest_views[0].get('layout_width')
    for element in monitor.elements():
        if element.get('layout_width')==old and element.get('layout_height')==old:
            # Use the next larger scalable resource at all supported display densities.
            size(element,82,82)
    result['res/bz.xml']=monitor.encode()
    choices=Doc(apk.read('res/3e.xml'))
    size(by_id(choices,0x7f09014b),57,70)
    multiplier=by_id(choices,0x7f09014f)
    multiplier.set('text',3,choices.pool.add('×4'))
    multiplier.set('textColor',COLOR,0xffffb787)
    result['res/3e.xml']=choices.encode()
    palettes={
        'res/hO.xml':{0xff7eac75:0xff577c6a,0xff456a45:0xff2e5145},
        'res/8l.xml':{0xffa45431:0xff8c472b,0xffd68b60:0xffb4663a},
        'res/Me.xml':{0xffc16355:0xffac5045,0xff743b34:0xff703832},
        'res/ig.xml':{0xff211b18:0xff1a2229,0xff322720:0xff303a42,0xffd68b60:0xffe39868,0xffa45330:0xff9b4e2e},
        'res/Kr.xml':{0xff342b26:0xff303a42,0xff211f1f:0xff1c242b,0xff735442:0xffa86745},
        'res/Kl.xml':{0xffe7a170:0xffffb88f,0x80462919:0xa3422b20,0x12e39a69:0x24e39a69,0x05bc5d33:0x28bc5d33},
        'res/u4.xml':{0xffbc5d33:0xffaa532e},
        'res/x5.xml':{0xffe4a780:0xffefb48b},
        'res/-b.xml':{0xffe4a780:0xffefb48b},
        'res/NW1.xml':{0xff675045:0xff3b464f},
    }
    for path,palette in palettes.items():
        doc=Doc(apk.read(path))
        changed=set()
        for element in doc.elements():
            for attr in ('color','startColor','endColor','centerColor'):
                v=element.get(attr)
                if v in palette:
                    element.set(attr,COLOR,palette[v])
                    changed.add(v)
        assert changed==set(palette), (path,changed)
        result[path]=doc.encode()
    return result
