"""Record spectator-visible frames on Android devices without a hardware video encoder."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

out = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp)
    samples = []
    start = time.monotonic()
    while time.monotonic() - start < 5 or len(samples) < 7:
        at = time.monotonic()
        filename = f'frame-{len(samples):03}.png'
        with (directory / filename).open('wb') as stream:
            subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=stream, check=True, timeout=10)
        samples.append((at, filename))
    end = time.monotonic()
    lines = []
    for index, (at, name) in enumerate(samples):
        until = samples[index + 1][0] if index + 1 < len(samples) else end
        lines.extend([f"file '{name}'", f'duration {until - at:.4f}'])
    lines.append(f"file '{samples[-1][1]}'")
    (directory / 'frames.txt').write_text('\n'.join(lines) + '\n')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f','concat',
                    '-i','frames.txt','-vf','scale=960:540','-r','24','-pix_fmt','yuv420p',
                    '-c:v','libx264','-movflags','+faststart',str(out)], cwd=directory, check=True)
