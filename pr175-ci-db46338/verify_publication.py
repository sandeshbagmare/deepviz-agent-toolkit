"""Read pinned Git image blobs; verify the immutable publication preserves originals."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

started = time.perf_counter()
out = Path(__file__).parent
root = Path('C:/Users/bagma/dv-v1/wt/R1-evidence')
pin = 'b8e548aadf15c888e143aa534ffb3ecbaf977d32'
count = 0
for artifact, folder in (('red/r1-line-legend-red-1', 'pr175-before-2051136'),
                         ('final-green/r1-line-legend-green-1', 'pr175-final-db46338')):
    evidence = out / artifact
    declared = json.loads((evidence / 'published/image-provenance.json').read_text())
    for relative, info in declared.items():
        blob = subprocess.check_output(['git', '-C', str(root), 'show', f'{pin}:{folder}/{relative}'])
        original = (evidence / relative).read_bytes()
        assert blob == original
        assert hashlib.sha256(blob).hexdigest() == info['sha256']
        count += 1
assert count == 36
proof = {'evidence_pin': pin, 'published_png_blobs_checked': count,
         'all_equal_originals': True, 'resizes': 0, 'reencodes': 0,
         'elapsed_seconds': round(time.perf_counter() - started, 4)}
(out / 'publication-pin-proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2))
