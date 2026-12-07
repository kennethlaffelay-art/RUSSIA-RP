import pathlib,re,sys
s=pathlib.Path(sys.argv[1]).read_text()
assert re.search(r'Signer #1 certificate SHA-256 digest: 464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939',s,re.I)
assert any(l.startswith('Verified using v2 scheme') and l.endswith(': true') for l in s.splitlines())
print('Reviewed signing identity and APK Signature Scheme v2 verified')
