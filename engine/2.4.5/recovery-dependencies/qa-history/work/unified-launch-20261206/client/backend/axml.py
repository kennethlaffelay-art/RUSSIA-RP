"""Bounded Android binary XML reader/editor; existing string/resource IDs stay stable."""
import struct

NO = 0xffffffff


def chunks(data, start=8):
    at = start
    while at < len(data):
        kind, header, size = struct.unpack_from('<HHI', data, at)
        if size < header or header < 8 or at + size > len(data):
            raise ValueError('Invalid AXML chunk bounds')
        yield at, kind, header, data[at:at+size]
        at += size
    if at != len(data):
        raise ValueError('AXML trailing bytes')


class Manifest:
    def __init__(self, data):
        kind, header, size = struct.unpack_from('<HHI', data)
        if kind != 3 or header != 8 or size != len(data):
            raise ValueError('Expected complete Android binary XML')
        self.data = data
        self.parts = list(chunks(data))
        self.pool_index = next(i for i, p in enumerate(self.parts) if p[1] == 1)
        pool = self.parts[self.pool_index][3]
        self.pool = pool
        _, self.pool_header, _, count, style_count, self.flags, strings_start, styles_start = struct.unpack_from('<HHIIIIII', pool)
        self.style_offsets = pool[self.pool_header+4*count:self.pool_header+4*(count+style_count)]
        self.styles = pool[styles_start:] if styles_start else b''
        self.style_count = style_count
        self.strings = []
        self.encoded = []
        end = styles_start or len(pool)
        for offset in struct.unpack_from('<'+'I'*count, pool, self.pool_header):
            at = strings_start + offset
            begin = at
            if self.flags & 0x100:
                _, at = self.length8(pool, at)
                length, at = self.length8(pool, at)
                value = pool[at:at+length].decode('utf-8')
                at += length+1
            else:
                length, at = self.length16(pool, at)
                value = pool[at:at+length*2].decode('utf-16le')
                at += length*2+2
            if at > end:
                raise ValueError('String exceeds string pool')
            self.strings.append(value)
            self.encoded.append(pool[begin:at])

    @staticmethod
    def length8(data, at):
        value = data[at]; at += 1
        if value & 0x80:
            value = ((value & 0x7f) << 8) | data[at]; at += 1
        return value, at

    @staticmethod
    def length16(data, at):
        value = struct.unpack_from('<H', data, at)[0]; at += 2
        if value & 0x8000:
            value = ((value & 0x7fff) << 16) | struct.unpack_from('<H', data, at)[0]; at += 2
        return value, at

    def text(self, index):
        return None if index == NO else self.strings[index]

    def add_string(self, value):
        if value in self.strings:
            return self.strings.index(value)
        units = len(value.encode('utf-16le')) // 2
        if self.flags & 0x100:
            raw = value.encode('utf-8')
            def size(n):
                return bytes([n]) if n < 128 else bytes([(n >> 8) | 0x80, n & 255])
            encoded = size(units)+size(len(raw))+raw+b'\0'
        else:
            prefix = struct.pack('<H', units) if units < 0x8000 else struct.pack('<HH', (units >> 16) | 0x8000, units & 65535)
            encoded = prefix+value.encode('utf-16le')+b'\0\0'
        self.strings.append(value); self.encoded.append(encoded)
        return len(self.strings)-1

    def start(self, part):
        at, kind, header, data = part
        if kind != 0x102:
            return None
        namespace, name, attr_start, attr_size, count = struct.unpack_from('<IIHHH', data, 16)
        attrs = []
        for i in range(count):
            offset = 16+attr_start+i*attr_size
            ns, key, raw, value_size, zero, typ, val = struct.unpack_from('<IIIHBBI', data, offset)
            attrs.append({'name': self.text(key), 'namespace': self.text(ns), 'raw': self.text(raw),
                          'type': typ, 'value': self.text(val) if typ == 3 else val, 'offset': offset})
        return {'tag': self.text(name), 'attributes': attrs, 'line': struct.unpack_from('<I', data, 8)[0]}

    def events(self):
        for i, part in enumerate(self.parts):
            value = self.start(part)
            if value:
                yield i, value

    def build_pool(self):
        offsets, strings = [], bytearray()
        for raw in self.encoded:
            offsets.append(len(strings)); strings.extend(raw)
        strings.extend(b'\0' * (-len(strings) % 4))
        start = self.pool_header+4*len(offsets)+len(self.style_offsets)
        styles_start = start+len(strings) if self.styles else 0
        extra_header = self.pool[28:self.pool_header]
        size = start+len(strings)+len(self.styles)
        return struct.pack('<HHIIIIII', 1, self.pool_header, size, len(offsets), self.style_count,
                           self.flags & ~1, start, styles_start)+extra_header+struct.pack('<'+'I'*len(offsets), *offsets)+self.style_offsets+strings+self.styles

    def serialize(self, parts=None):
        data = [p[3] for p in (parts or self.parts)]
        data[self.pool_index] = self.build_pool()
        body = b''.join(data)
        return struct.pack('<HHI', 3, 8, 8+len(body))+body


def inspect(data):
    manifest = Manifest(data)
    return [{'index': i, **event} for i, event in manifest.events()]


def patch_fullscreen_launcher(data):
    """Set only the game launcher's landscape/config handling; preserve JNI components."""
    xml = Manifest(data)
    candidates = [(i, e) for i, e in xml.events() if e['tag'] == 'activity' and any(a['name'] == 'name' and a['value'] == 'com.russiarp.unified.LauncherActivity' for a in e['attributes'])]
    if len(candidates) != 1:
        raise ValueError('Expected exactly one unified launcher')
    index, event = candidates[0]
    attrs = {a['name']: a for a in event['attributes']}
    if 'screenOrientation' not in attrs:
        raise ValueError('Expected donor orientation attribute')
    # These platform attribute names/IDs already exist in the donor resource map.
    resource_map = next(part[3] for part in xml.parts if part[1] == 0x180)
    resources = struct.unpack('<' + 'I' * ((len(resource_map)-8)//4), resource_map[8:])
    config_name = xml.strings.index('configChanges')
    if resources[config_name] != 16842783:
        raise ValueError('Unexpected android:configChanges resource ID')
    raw = bytearray(xml.parts[index][3])
    orientation = attrs['screenOrientation']['offset']
    struct.pack_into('<I', raw, orientation+8, NO)
    struct.pack_into('<HBBI', raw, orientation+12, 8, 0, 16, 6)  # sensorLandscape
    flags = 0x20 | 0x80 | 0x100 | 0x400 | 0x800 | 0x1000
    if 'configChanges' in attrs:
        position = attrs['configChanges']['offset']
        struct.pack_into('<I', raw, position+8, NO)
        struct.pack_into('<HBBI', raw, position+12, 8, 0, 17, flags)
    else:
        attr_start, attr_size, count = struct.unpack_from('<HHH', raw, 24)
        if attr_size != 20:
            raise ValueError('Unexpected manifest attribute size')
        insert_index = next((i for i, a in enumerate(event['attributes']) if resources[struct.unpack_from('<I', raw, a['offset']+4)[0]] > 16842783), count)
        position = 16 + attr_start + insert_index * attr_size
        namespace = xml.strings.index('http://schemas.android.com/apk/res/android')
        raw[position:position] = struct.pack('<IIIHBBI', namespace, config_name, NO, 8, 0, 17, flags)
        struct.pack_into('<I', raw, 4, len(raw))
        struct.pack_into('<H', raw, 28, count+1)
        for offset in (30,32,34):
            value = struct.unpack_from('<H', raw, offset)[0]
            if value and value >= insert_index+1:
                struct.pack_into('<H', raw, offset, value+1)
    part = xml.parts[index]
    xml.parts[index] = (part[0], part[1], part[2], bytes(raw))
    result = xml.serialize()
    before, after = list(Manifest(data).events()), list(Manifest(result).events())
    if len(before) != len(after):
        raise ValueError('Fullscreen patch changed component count')
    for (old_index, a), (new_index, b) in zip(before, after):
        if old_index != new_index or a['tag'] != b['tag']:
            raise ValueError('Fullscreen patch changed component order')
        old = {x['name']:(x['namespace'],x['type'],x['value']) for x in a['attributes']}
        new = {x['name']:(x['namespace'],x['type'],x['value']) for x in b['attributes']}
        if old_index == index:
            for name in ('screenOrientation','configChanges'):
                old.pop(name,None);new.pop(name,None)
        if old != new:
            raise ValueError('Fullscreen patch modified an unrelated attribute')
    return result


def patch_install_identity(data, package='com.russiarp.client', label='RUSSIA RP 2'):
    """Preserve absolute JNI classes while registering an installable app identity."""
    if package != 'com.russiarp.client' or label != 'RUSSIA RP 2':
        raise ValueError('Unreviewed installation identity')
    xml = Manifest(data)
    old = 'com.russiarp.moshud'
    for index, event in list(xml.events()):
        raw = bytearray(xml.parts[index][3]); dirty = False
        attrs = {a['name']: a['value'] for a in event['attributes']}
        for attr in event['attributes']:
            value, new = attr['value'], None
            if attr['type'] == 3 and isinstance(value, str) and (value == old or value.startswith(old + '.')):
                new = package + value[len(old):]
            if attr['name'] == 'label' and (event['tag'] == 'application' or event['tag'] == 'activity' and attrs.get('name') == 'com.russiarp.unified.LauncherActivity'):
                new = label
            if new is None: continue
            encoded = xml.add_string(new); offset = attr['offset']
            struct.pack_into('<I', raw, offset + 8, encoded)
            struct.pack_into('<HBBI', raw, offset + 12, 8, 0, 3, encoded)
            dirty = True
        if dirty:
            part = xml.parts[index]; xml.parts[index] = (part[0], part[1], part[2], bytes(raw))
    return xml.serialize()


def patch_launcher(data, *, activity='com.russiarp.unified.LauncherActivity',
                   version_code=81, version_name='2.0.0',
                   expected_activity='com.russiarp.moscow.setup.LiteImportActivity'):
    """Change exactly launcher-name + manifest version attributes.

    No resource relinking, component cloning, app/package/SDK/permission change,
    native-library manipulation or DEX override. Existing pool indices stay put.
    Returns binary XML bytes; raises on ambiguous/missing expected structure.
    """
    if not activity or not isinstance(version_code, int) or not 1 <= version_code <= 0x7fffffff:
        raise ValueError('Invalid launcher/version')
    if not version_name or len(version_name) > 128:
        raise ValueError('Invalid version name')
    xml = Manifest(data)
    stack, candidates = [], []
    launcher_start = None
    actions, categories = set(), set()
    for i, part in enumerate(xml.parts):
        if part[1] == 0x102:
            event = xml.start(part)
            stack.append(event['tag'])
            attrs = {a['name']:a for a in event['attributes']}
            if event['tag'] == 'activity':
                launcher_start = i; actions, categories = set(), set()
            if launcher_start is not None and event['tag'] == 'action':
                actions.add(attrs.get('name', {}).get('value'))
            if launcher_start is not None and event['tag'] == 'category':
                categories.add(attrs.get('name', {}).get('value'))
        elif part[1] == 0x103:
            tag = xml.text(struct.unpack_from('<I', part[3], 20)[0])
            if not stack or stack.pop() != tag:
                raise ValueError('Unbalanced AXML element stack')
            if tag == 'activity':
                if 'android.intent.action.MAIN' in actions and 'android.intent.category.LAUNCHER' in categories:
                    candidates.append(launcher_start)
                launcher_start = None
    if len(candidates) != 1:
        raise ValueError('Expected exactly one MAIN/LAUNCHER activity')
    start = candidates[0]
    original_name = next(a for a in xml.start(xml.parts[start])['attributes'] if a['name'] == 'name')['value']
    if original_name != expected_activity:
        raise ValueError('Donor launcher does not match pinned contract')

    def replace_attr(index, name, value, value_type):
        part = xml.parts[index]
        event = xml.start(part)
        matches = [a for a in event['attributes'] if a['name'] == name and a['namespace'] == 'http://schemas.android.com/apk/res/android']
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one android:{name}')
        raw = bytearray(part[3]); offset = matches[0]['offset']
        if value_type == 3:
            string_index = xml.add_string(value)
            struct.pack_into('<I', raw, offset+8, string_index)
            struct.pack_into('<HBBI', raw, offset+12, 8, 0, 3, string_index)
        else:
            struct.pack_into('<I', raw, offset+8, NO)
            struct.pack_into('<HBBI', raw, offset+12, 8, 0, value_type, value)
        xml.parts[index] = (part[0], part[1], part[2], bytes(raw))

    root = [i for i, event in xml.events() if event['tag'] == 'manifest']
    if len(root) != 1:
        raise ValueError('Expected one manifest root')
    replace_attr(start, 'name', activity, 3)
    replace_attr(root[0], 'versionCode', version_code, 16)
    replace_attr(root[0], 'versionName', version_name, 3)
    result = xml.serialize()
    parsed = Manifest(result)
    old_events, new_events = list(Manifest(data).events()), list(parsed.events())
    if len(old_events) != len(new_events):
        raise ValueError('Patch changed component count')
    for (old_index, old), (new_index, new) in zip(old_events, new_events):
        if old_index != new_index or old['tag'] != new['tag']:
            raise ValueError('Patch changed element ordering')
        for a, b in zip(old['attributes'], new['attributes']):
            changed = old_index == start and a['name'] == 'name' or old_index == root[0] and a['name'] in ('versionCode','versionName')
            if not changed and a != b:
                raise ValueError('Patch changed another manifest attribute')
    if parsed.strings[:len(Manifest(data).strings)] != Manifest(data).strings:
        raise ValueError('Patch changed existing string indices')
    return result
