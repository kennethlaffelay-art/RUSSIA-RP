"""Separate explicit decoded-content sampling fallback for GLES QA.

Original BC encoded fixture bytes remain in each input. Pillow13 CPU-decoded
RGBA oracle texels are uploaded as RGBA8 to verify GPU mip selection/filtering.
This NEVER counts as native BC driver support or native Game fallback proof.
The original native-compressed-upload fixture and executable stay immutable.
"""
import pathlib
import subprocess

import texture_mips as m


def main():
    folder = m.HERE / 'gpu-fixture'
    source = folder / 'texture_fixture.cpp'
    if m.file_pin(source)['sha256'] != '559e7142a249a2975a81f2a8bfa959466c8ae50e94e4257ab52417679744b6a5':
        raise ValueError('Frozen native fixture source changed')
    text = source.read_text('utf8')
    edits = [
        ('else glCompressedTexImage2D(GL_TEXTURE_2D,i,t.format,l.w,l.h,0,l.data.size(),l.data.data());',
         'else glTexImage2D(GL_TEXTURE_2D,i,GL_RGBA,l.w,l.h,0,GL_RGBA,GL_UNSIGNED_BYTE,l.rgba.data());'),
        ('bool supported=t.format==0x8363||std::find(formats.begin(),formats.end(),GLint(t.format))!=formats.end();',
         'bool supported=true; // Explicit software-decoded-content path, not native BC upload.'),
        ('rrp-real-gles-texture-qa-v1', 'rrp-real-gles-decoded-content-qa-v1'),
        ('\\\"allFormatsSupported\\\":', '\\\"allDecodedContentUploaded\\\":'),
        ('\\\"physicalARMGameTested\\\":false,', '\\\"nativeCompressedDriverProof\\\":false,\\\"decodedContentSampling\\\":true,\\\"softwareDecoder\\\":\\\"Pillow13 CPU RGBA8; original encoded payload separately pinned\\\",\\\"physicalARMGameTested\\\":false,'),
    ]
    for before, after in edits:
        if text.count(before) != 1:
            raise ValueError('Fixture source anchor differs: ' + before)
        text = text.replace(before, after)
    header = '// DECODED-CONTENT QA ONLY. BC payloads CPU-decoded by Pillow, then RGBA8 upload.\n// Native compressed-upload fixture is separately frozen and retains unsupported results.\n'
    out = folder / 'texture_decoded_content.cpp'
    out.write_text(header + text, encoding='utf8', newline='\n')
    ndk = pathlib.Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
    executable = folder / 'texture-decoded-content-x86_64'
    command = [str(ndk / 'x86_64-linux-android26-clang++.cmd'), '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-fPIE', '-pie', '-static-libstdc++', str(out), '-lEGL', '-lGLESv2', '-o', str(executable)]
    result = subprocess.run(command, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    (folder / 'decoded-build.log').write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise ValueError('Decoded-content fixture build failed')
    report = {'schema': 'rrp-decoded-content-fixture-source-v1', 'source': m.file_pin(out), 'executable': m.file_pin(executable),
              'nativeFixtureUnmodified': m.file_pin(source), 'fixtureManifest': m.file_pin(folder / 'manifest.json'),
              'nativeCompressedProof': False, 'decodedContentSampling': True, 'generator': m.file_pin(pathlib.Path(__file__))}
    m.write_json(folder / 'decoded-build-report.json', report)
    print(report)


if __name__ == '__main__':
    main()
