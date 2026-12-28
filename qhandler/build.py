"""Build the page-relocatable Q handler with ca65/ld65. Supply an output directory."""
from pathlib import Path
import struct
import subprocess
import sys

src = Path(__file__).resolve().parent
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
names = 'NAV FIELD FIELDNAME FIELDS SELECT_LIST META CONFIG GUARD CONTROL WAIT BIND EDIT EDITFIELDS REVERT SAVE SAVE_ALL RELOAD RAW READCHUNK SEEK TELL STREAMWRITE WRITECHUNK FINISH'
codes = {f'Q_{name}': i for i, name in enumerate(names.split(), 64)}
codes.update(Q_DEVICE=121, Q_VERSION=3, Q_START=1, Q_OPEN=2, Q_CLOSE=3, Q_EXECUTE=4,
             Q_NONTRAP=16, Q_CAP_DIAGNOSTICS=1024, Q_CAP_NONTRAP=2048, Q_CAP_FAILED_OPEN=4096,
             Q_CAP_MANAGED=8192, Q_CAP_CATALOG=16384, Q_CAP_SYSTEM=32768, Q_OPEN_DISCOVERY=192, Q_VALUE_PART=11, Q_VALUE=12,
             Q_CAP_SAVE=0x200000, Q_CAP_JOIN_SAVE=0x400000, Q_CAP_MIXED_SAVE=0x800000, Q_CAP_SAVE_META=0x1000000,
             Q_COLUMN_WRITABLE=16, Q_COLUMN_OFFSET=17, Q_COLUMN_WRITE_ERROR=18, Q_SAVED_COUNT=6,
             Q_CAP_RELOAD=0x2000000, Q_RESULT_RELOADABLE=10, Q_RESULT_SQL=12, Q_EXECUTION_SQL=10,
             Q_CAP_BIND=0x4000000, Q_CAP_NAMES=0x8000000, Q_CAP_BLOB=0x10000000,
             Q_OPEN_CANCEL=24, Q_OPEN_ASYNC=23, Q_OPEN_BINARY=22, Q_BINARY=8, Q_OPEN_STREAM=20, Q_STREAM_PART=21, Q_OPEN_RAW=19, Q_OPEN_BIND=15, Q_BIND_PART=16, Q_BIND_FINAL=17, Q_CLEAR_BINDS=18,
             Q_REQUIRED_CAPS=0xffffffff, Q_REQUIRED_HIGH=63, Q_EXECUTION=4, Q_DIAGNOSTIC=5, Q_FAILED_OPEN=9,
             Q_POSITION=7, Q_APPEND=8, Q_ABANDON=9, Q_OPEN_CONFIRMED=10, Q_OPEN_SAVE=13, Q_OPEN_RELOAD=14, Q_READONLY=2, Q_PAGE=224,
             Q_POINT=37, Q_NOTE=38, Q_POINT_RADIX=32768, Q_POINT_MAX=8388607,
             Q_NAV_ABSOLUTE=6, Q_NAV_MAX=16777215, Q_ABANDON_TRANSFER=2)
for ext, fmt in [('inc','{} = {}'), ('h','#define {} {}')]:
    (out/f'q.{ext}').write_text(''.join(fmt.format(k,v)+'\n' for k,v in codes.items()))


def link(name, base):
    config = f'MEMORY {{ RAM: start = ${base:04x}, size = $4000, file = %O; }} SEGMENTS {{ CODE: load = RAM, type = ro; }}'
    (out/'q.cfg').write_text(config)
    subprocess.run(['ca65','-I',str(out),str(src/(name+'.s')),'-o',name+'.o','-l',name+'.lst'], cwd=out, check=True)
    subprocess.run(['ld65','-C','q.cfg',name+'.o','-o',name+'.bin','-Ln',name+'.lbl'], cwd=out, check=True)
    return (out/(name+'.bin')).read_bytes()


# Compare two links to identify just the address high bytes (including vectors).
other = link('resident',0x4100)
image = link('resident',0x4000)
assert len(image) == len(other)
fixups = [i for i,(a,b) in enumerate(zip(image,other)) if a != b]
assert all(other[i] == image[i]+1 for i in fixups)
labels = {line.split()[2]: int(line.split()[1], 16)
          for line in (out/'resident.lbl').read_text().splitlines()}
assert labels['.vectors'] == 0x4000 and labels['.install'] == 0x4015
pages = (len(image)+255)//256
assert pages <= 29
(out/'reloc.inc').write_text(f'PAGES = {pages}\nSIZE = {len(image)}\nREPLY = {labels[".reply"]-0x4000}\n')
(out/'payload.inc').write_text(
    ''.join('.byte '+','.join(map(str,image[i:i+32]))+'\n' for i in range(0,len(image),32))+
    'fixups:\n'+''.join(f'.word payload+{i}\n' for i in fixups)+'.word 0\n')
loader = link('loader',0x6000)
assert 0x6000 + len(loader) <= 0xa000
(out/'QHANDLER.XEX').write_bytes(struct.pack('<HHH',65535,0x6000,0x5fff+len(loader))+loader+
                                struct.pack('<HHH',0x2e0,0x2e1,0x6000))
print('Resident', len(image), 'reserved', pages*256, 'fixups', len(fixups), 'loader including payload',len(loader))
