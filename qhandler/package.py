"""Create a fresh single-density DOS 2.5 boot disk from a user-supplied system ATR."""
from pathlib import Path
import argparse
import struct

HERE = Path(__file__).resolve().parent
SAMPLES = HERE.parent / 'examples/atari/q'
ALIASES = dict(demo='HELLO', fields='DEMO', fieldtest='TEST', brown='CSV', navigation='NAV',
               sequential='SEQ', recovery='RECOVER', metadata='META')
ENTRY = struct.Struct('<BHH11s')


def listings():
    for src in sorted(SAMPLES.glob('*.bas')):
        name = ALIASES.get(src.stem, src.stem.upper())
        if not 1 <= len(name) <= 8 or not name.isalnum():
            raise ValueError(f'Invalid DOS name for {src}')
        yield name, src


def offset(n):
    return 16 + (n-1)*128


def read_file(image, index, used):
    flags, count, sector, name = ENTRY.unpack_from(image, offset(361)+16*index)
    if flags != 0x42 or not count:
        raise ValueError(f'Invalid directory entry {index}')
    data = bytearray()
    for _ in range(count):
        if sector in used or not 1 <= sector < 720:
            raise ValueError(f'Invalid or reused sector {sector}')
        used.add(sector)
        block = image[offset(sector):offset(sector+1)]
        if block[125] >> 2 != index or block[127] > 125:
            raise ValueError(f'Invalid sector link in {name!r}')
        data.extend(block[:block[127]])
        sector = int.from_bytes(block[125:127], 'big') & 1023
    if sector:
        raise ValueError(f'Unexpected continuation of {name!r}')
    return name, data


def boot_disk(template, output, executable, samples=()):
    image = bytearray(template.read_bytes())
    if len(image) != offset(721) or image[:6] != bytes.fromhex('96 02 80 16 80 00'):
        raise ValueError('Expected a 720-sector, 128-byte ATR')
    reserved = {0, 1, 2, 3, *range(360, 369)}
    used = reserved.copy()
    files = [read_file(image, i, used) for i in range(2)]
    if [name for name, _ in files] != [b'DOS     SYS', b'DUP     SYS']:
        raise ValueError('First two entries must be DOS.SYS and DUP.SYS')
    files.extend([(b'AUTORUN SYS', executable.read_bytes()), (b'MEM     SAV', b'')])
    for name, src in samples:
        files.append((f'{name:<8}LST'.encode('ascii'), src.read_text('ascii').replace('\n','\x9b').encode('latin1')))
    if len(files) > 64 or len(dict(files)) != len(files):
        raise ValueError('Directory full or duplicate filename')

    system = image[:offset(4)]
    # Keep the boot sectors and original DOS and DUP chains at their physical addresses.
    image[offset(361)+32:offset(369)] = bytes(992)
    free = [n for n in range(1,720) if n not in used]
    for n in free + [720]:
        image[offset(n):offset(n+1)] = bytes(128)
    for i, (name, data) in enumerate(files[2:], 2):
        count = max(1, (len(data)+124)//125)
        if count > len(free):
            raise ValueError('Disk full')
        chain, free = free[:count], free[count:]
        ENTRY.pack_into(image, offset(361)+16*i, 0x42, count, chain[0], name)
        for j, n in enumerate(chain):
            block = data[j*125:j*125+125]
            link = chain[j+1] if j+1 < count else 0
            image[offset(n):offset(n+1)] = block.ljust(125,b'\0') + struct.pack('>HB',1024*i+link,len(block))
    vtoc = offset(360)
    image[vtoc:vtoc+128] = bytes(128)
    struct.pack_into('<BHH',image,vtoc,2,707,len(free))
    for n in free:
        image[vtoc+10+n//8] |= 128 >> (n%8)
    if image[:offset(4)] != system:
        raise ValueError('Boot sectors changed')
    seen = reserved.copy()
    for i, expected in enumerate(files):
        if read_file(image,i,seen) != expected:
            raise ValueError(f'Content mismatch in entry {i}')
    for n in range(720):
        if bool(image[vtoc+10+n//8] & (128 >> (n%8))) != (n not in seen):
            raise ValueError('Incorrect allocation bitmap')
    with output.open('xb') as disk:
        disk.write(image)
    print(f'{output}: {len(files)-4} listings, {len(free)} free sectors')


def package(template, output):
    boot_disk(template, output, HERE/'QHANDLER.XEX', listings())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    package(args.template, args.output)
