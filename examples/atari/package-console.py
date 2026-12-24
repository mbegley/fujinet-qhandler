"""Make a standalone SQL Manager disk from a local DOS 2.5 system ATR."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from qhandler.package import boot_disk


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    boot_disk(args.template, args.output, ROOT/'examples/xex/console.xex')
