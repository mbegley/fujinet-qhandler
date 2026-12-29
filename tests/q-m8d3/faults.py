"""Synthetic service for a single pre-opened writable channel. No actual SQL."""
from pathlib import Path
import re
import struct
import sys
from py65.devices.mpu6502 import MPU

if not __debug__:
    raise SystemExit('assertions required')


def run(fault='', index=0, length=225):
    cpu = MPU()
    m = cpu.memory
    m[0x4000:0x4000+len(image)] = image
    for key, val in dict(active=0, owner=1, valid=1).items():
        m[sym[key]] = val
    initial = struct.pack('<BBBBQII', 3,0,0,0,1234,1,0)
    m[sym['identity']:sym['identity']+20] = initial
    op = 65 if fault == 'field' else 4
    expected = struct.pack('<BBBBQII', 3,0,0,op,1234,1,1)
    calls = []
    data = b'x'*(length-1)+b'\x9b'
    dcb = list(range(12))
    m[768:780] = dcb

    def bus():
        dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack('<BBBBHHHH', bytes(m[768:780]))
        assert (dev,unit,timeout) == (121,1,5)
        cmd = chr(cmd)
        calls.append(cmd)
        if cmd in 'TK':
            packet = bytes(m[addr:addr+size])
            assert direction == 128 and aux == size
            if cmd == 'T':
                body = b'' if fault == 'field' else b'SELECT 1'
                assert packet == expected+struct.pack('<IIHBB',0,len(body),len(body),3,0)+body
            else:
                action = 2 if fault == 'cancel' else 1
                assert packet == expected+bytes(10)+bytes([action,0])
                if fault == 'cancel':
                    return 138
            return 138 if cmd == fault or (fault == 'retry' and calls.count(cmd)==1) else 1
        assert direction == 64
        if cmd == 'U':
            assert size == 64 and aux == 0
            reply = bytearray(expected)+bytearray(44)
            reply[24:28] = length.to_bytes(4,'little')
            reply[28], reply[30], reply[32], reply[34], reply[60] = 32,2,4,1,1
            if fault == 'status':
                reply[index] ^= 1
            if fault in ('error','field'):
                reply[30], reply[31], reply[34], reply[60] = 3,index,0,0
        else:
            assert cmd == 'Y' and size == 256 and aux == calls.count('Y')-1
            start = aux*224
            part = data[start:start+224]
            last = int(start+len(part)==length)
            header = (struct.pack('<HHBB6x',start,length,len(part),last) if packed else
                      struct.pack('<IIHBB',start,length,len(part),last,0))
            reply = bytearray(expected+header+part.ljust(224,b'\0'))
            if fault == 'page':
                reply[index] ^= 1
        if fault == cmd:
            return 138
        m[addr:addr+size] = reply
        return 1

    def invoke(label, a=0):
        cpu.pc, cpu.a, cpu.x = sym[label], a, 0
        cpu.stPushWord(0x60f)
        for _ in range(20000):
            if cpu.pc == 0x610:
                assert cpu.sp == 255 and m[768:780] == dcb
                return cpu.y
            if cpu.pc == 0xe459:
                cpu.y = bus()
                cpu.pc = cpu.stPopWord()+1
            else:
                cpu.step()
        raise AssertionError('timeout')

    if fault == 'cancel':
        m[sym['identity']:sym['identity']+20] = expected
        m[sym['frame']:sym['frame']+32] = [255]*32
        assert invoke('cancelPending') == 138 and calls == ['K','K']
        return
    if fault == 'field':
        status = invoke('request', op)
        assert calls == ['T', 'U']
        if not 1 <= index <= 20 or index == 13:
            assert not m[sym['valid']] and status == 144
        else:
            assert m[sym['valid']]
        return status
    m[0x22] = 11
    if fault == 'invalid':
        assert invoke('put', 1) == 144 and not calls and m[sym['poison']]
        return
    for ch in b'SELECT 1':
        assert invoke('put',ch) == 1 and not calls
    status = invoke('put',155)
    if fault == 'error':
        assert status >= 128
        return status, ''.join(calls)
    if fault in ('T','U','K','status'):
        assert status >= 128 and not m[sym['valid']] and m[sym['parked']+11] == 4, (fault,index,status,calls)
        assert calls == list(dict(T='TT',U='TUU',K='TUKK',status='TU')[fault])
        return
    assert status == 1 and calls == list('TTUKK' if fault == 'retry' else 'TUK'), calls
    m[0x22] = 7
    if fault == 'page':
        assert invoke('get') == 144 and not m[sym['valid']] and not m[sym['skip']], index
        return
    for ch in data:
        assert invoke('get') == 1 and cpu.a == ch
    assert calls.count('Y') == (length+223)//224


if len(sys.argv) == 3:
    builds = {'base': Path(sys.argv[1]), 'production': Path(sys.argv[2])}
else:
    builds = {v: Path(sys.argv[1])/v/'link' for v in ('base','A','same','fast','C','D')}
for variant, folder in builds.items():
    packed = variant in ('C','D')
    image = (folder/'resident.bin').read_bytes()
    sym = {name: 0x4000+int(offset,16) for offset,name in re.findall(
        r'^([0-9A-F]{6})r 1 .{14}([A-Za-z_]\w*):', (folder/'resident.lst').read_text(), re.M)}
    for length in (1,223,224,225,448,449):
        run(length=length)
    for failure in ('invalid','retry','T','U','K'):
        run(failure)
    for byte in [*range(32),33]:
        run('page', byte, 2)
    for byte in [*range(20),28,29,30,31,33,35,60,61]:
        run('status',byte)
    errors = [run('error', code) for code in range(1,21)]
    # The historical leaf-sharing sketches missed the cancel fall-through.
    if variant in ('base','production'):
        run('cancel')
    field = [run('field', code) for code in range(256)]
    assert field[1] == 132 and field[20] == 144
    if variant == 'base':
        control = errors, field
    assert (errors, field) == control
    print(variant, 'passed')
