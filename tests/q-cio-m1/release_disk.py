"""Build a local test ATR from a licensed single-density DOS 2.5 template."""
import argparse
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'qhandler'))
from package import boot_disk

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--native',action='store_true')
    args = parser.parse_args()
    handler = root/'qhandler/QHANDLER.XEX'
    if not args.native:
        boot_disk(args.template,args.output,handler,[('RELEASE',Path(__file__).with_name('release.bas'))])
        return

    # Let DOS call the installer via INITAD before loading the client's RUNAD.
    image = handler.read_bytes()
    client = (root/'examples/xex/block.xex').read_bytes()
    if image[-6:] != bytes.fromhex('e002e1020060') or client[:4] != bytes.fromhex('ffff0040'):
        raise ValueError('Unexpected installer or block client layout')
    with tempfile.TemporaryDirectory() as work:
        combined = Path(work)/'test.xex'
        combined.write_bytes(image[:-6]+bytes.fromhex('e202e3020060')+client[2:])
        boot_disk(args.template,args.output,combined)


if __name__ == '__main__':
    main()
