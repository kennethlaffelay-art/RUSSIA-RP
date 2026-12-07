import pathlib,re,sys
s=pathlib.Path(sys.argv[1]).read_text()
expected='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
digests=set()
for line in s.splitlines():
 match=re.search(r'certificate\s+SHA-256\s+digest:\s*([0-9a-f: ]+)',line,re.I)
 if match: digests.add(re.sub(r'[^0-9a-f]','',match.group(1).lower()))
assert digests=={expected}, 'Reviewed certificate digest differs: '+str(digests)
assert any(l.startswith('Verified using v2 scheme') and l.endswith(': true') for l in s.splitlines())
print('Reviewed signing identity and APK Signature Scheme v2 verified')
