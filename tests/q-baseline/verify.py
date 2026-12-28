"""Check pinned baseline inputs. Run in the reference checkout."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('assets',type=Path)
parser.add_argument('disks',type=Path)
args = parser.parse_args()
manifest = json.loads((here/'manifest.json').read_text())
for section,folder in [('source',here.parents[1]),('assets',args.assets),('disks',args.disks)]:
    for name,expected in manifest[section].items():
        actual = sha256((folder/name).read_bytes()).hexdigest()
        if actual!=expected:
            raise SystemExit(f'{section}/{name} expected {expected}, got {actual}')
    print(section,len(manifest[section]),'verified')
