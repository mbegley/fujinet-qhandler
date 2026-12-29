"""Probe installer page limits with a matching startup exchange replayed at SIOV."""
from pathlib import Path
import json
import struct
import sys

from py65.devices.mpu6502 import MPU


def exercise(image, packets, bottom, pages, fits, repeat=None):
    cpu = MPU()
    m = cpu.memory
    m[12:14] = [0, 6]
    m[0x600:0x604] = [0xee, 4, 6, 0x60]  # INC $0604 then RTS.
    m[0x2e5:0x2e9] = struct.pack('<HH', 0x9c20, bottom)
    m[0x340:0x350] = range(16)
    m[0x300:0x30c] = range(12)
    m[0x700:0x6000] = [0xa5]*0x5900
    start = (bottom+255) & ~255
    top = start + 256*pages
    trace = iter(packets)

    def invoke(pc):
        sp = cpu.sp
        cycles = cpu.processorCycles
        steps = 0
        low = sp
        cpu.pc = pc
        cpu.stPushWord(0x60f)
        for _ in range(200000):
            low = min(low, cpu.sp)
            if cpu.pc == 0x610:
                assert cpu.sp == sp
                assert m[0x340:0x350] == list(range(16))
                assert m[0x300:0x30c] == list(range(12))
                return steps, cpu.processorCycles-cycles, sp-low
            if cpu.pc == 0xe459:
                assert fits
                _, cmd, direction, timeout, size, aux, status, data = next(trace)
                assert struct.unpack('<BBHHHH',bytes(m[770:780])) == (
                    ord(cmd),direction,cpu.WordAt(772),timeout,size,aux)
                addr = cpu.WordAt(772)
                if direction == 128:
                    assert bytes(m[addr:addr+size]) == bytes.fromhex(data)
                else:
                    m[addr:addr+size] = bytes.fromhex(data)
                m[771] = cpu.y = status
                cpu.pc = cpu.stPopWord()+1
            elif cpu.pc == 0xe456:
                assert cpu.x == 0 and m[0x342] == 9
                cpu.y = 1
                cpu.pc = cpu.stPopWord()+1
            else:
                cpu.step()
                steps += 1
        raise AssertionError('installer instruction limit')

    # The loader checks space from current MEMLO before checking HATABS.
    # A repeat at the upper boundary must refuse without disturbing the first copy.
    for attempt in range(2 if fits else 1):
        if attempt:
            resident = m[start:top]
            hook = cpu.WordAt(12)
            if repeat is not None:
                image, repeat_pages = repeat
        else:
            repeat_pages = pages
        pos = 2
        while pos < len(image):
            a,b = struct.unpack_from('<HH',image,pos)
            pos += 4
            m[a:b+1] = image[pos:pos+b-a+1]
            pos += b-a+1
        metrics = invoke(cpu.WordAt(0x2e0))
        if bottom == 0x1c6c and not attempt:
            print("cold install steps, cycles, stack", *metrics)
        accepted = fits and (not attempt or top+repeat_pages*256 < 0x6000)
        assert cpu.y == (1 if accepted else 144), (hex(bottom),attempt,cpu.y)
        if attempt:
            assert m[start:top] == resident and cpu.WordAt(12) == hook
        if not fits:
            assert m[0x700:0x6000] == [0xa5]*0x5900
            assert cpu.WordAt(12)==0x600 and cpu.WordAt(0x2e7)==bottom
            assert 81 not in m[0x31a:0x33b:3]
            return
        assert next(trace,None) is None
        assert m[0x700:start] == [0xa5]*(start-0x700)
        assert m[top:0x6000] == [0xa5]*(0x6000-top)
        assert cpu.WordAt(0x2e7)==top and cpu.WordAt(0x31b)==start
        assert start <= cpu.WordAt(12) < top
    # Staging has been reused. Warm must chain and leave a foreign Q alone.
    m[0x6000:0xa000] = [0]*0x4000
    m[0x31a:0x31d] = [81, 1, 6]
    m[0x2e7:0x2e9] = struct.pack('<H',bottom)
    invoke(hook)
    assert m[0x604] == 1 and cpu.WordAt(12) == hook
    assert cpu.WordAt(0x2e7) == bottom and cpu.WordAt(0x31b) == 0x601
    m[0x31a:0x31d] = [0]*3
    m[0x2e7:0x2e9] = struct.pack('<H',bottom)
    invoke(cpu.WordAt(12))
    assert m[0x604] == 2 and cpu.WordAt(12) == hook
    assert m[0x31a:0x33b:3].count(81)==1 and cpu.WordAt(0x31b)==start
    assert cpu.WordAt(0x2e7)==top


if __name__ == '__main__':
    image = Path(sys.argv[1]).read_bytes()
    events = map(json.loads, Path(sys.argv[2]).read_text().splitlines())
    packets = [event for event in events if event[0]=='install']
    pages = int(sys.argv[3])
    last = 0x5f00-pages*256
    for base in (*range(0x700,last,256),0x1c6c,last-1,last,last+1,last+256):
        exercise(image,packets,base,pages,base<=last)
        print(hex(base),'fits' if base<=last else 'refused')

    if len(sys.argv) == 6:
        other, other_pages = Path(sys.argv[4]).read_bytes(), int(sys.argv[5])
        exercise(image, packets, 0x1c6c, pages, True, (other, other_pages))
        exercise(other, packets, 0x1c6c, other_pages, True, (image, pages))
        print('mixed-version repeat preserved both originals')
