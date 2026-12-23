"""M0 only. Supply Rev C and XL OS Rev 2 ROM paths, in that order. Requires py65."""
from pathlib import Path
import sys
import zlib

from py65.devices.mpu6502 import MPU


def rom(path, length, crc):
    data = Path(path).read_bytes()
    if len(data) != length or zlib.crc32(data) != crc:
        raise ValueError(f"Unexpected ROM {path}")
    return data


def run(program, note=None, memlo=0x2000, handler=None, limit=2000000):
    cpu = MPU()
    m = cpu.memory
    m[0xa000:0xc000] = basic
    m[0xc000:] = osrom

    def put(addr, value):
        m[addr:addr+2] = value.to_bytes(2, "little")

    def word(addr):
        return m[addr] + 256*m[addr+1]

    def back(status=1):
        cpu.y = status
        cpu.p = (cpu.p & 0x7d) | (status & 128)
        cpu.pc = (cpu.stPopWord()+1) & 65535

    m[0x6a] = 0xa0
    put(0x2e5, 0x9c20)
    put(0x2e7, memlo)
    m[17], m[82], m[83] = 255, 2, 39
    for i, device in enumerate(b'EPCKSQ'):
        addr = 0x31a + 3*i
        m[addr] = device
        put(addr+1, 0x1000+16*i)
        for j in range(6):
            put(0x1000+16*i+2*j, 0x1100+16*i+j-1)
    cpu.pc = 0xe46e  # CIOINV in isolation, no hardware reset
    cpu.stPushWord(0x1233)
    for _ in range(1000):
        if cpu.pc == 0x1234:
            break
        cpu.step()
    assert cpu.pc == 0x1234 and m[0x329] == ord('Q')
    assert m[0x340:0x3c0:16] == [255]*8
    m[0x340], m[0x341], m[0x34a] = 0, 1, 12
    put(0x346, 0x1102)
    if handler:
        handler.install(cpu)
    cpu.pc = 0xa000
    lines = iter(program.splitlines())
    source = iter(b'Dan, Brown\x9bBook\x9b12.34\x9b1234567890\x9bNEXT\x9b')
    screen, output, calls = bytearray(), bytearray(), []
    point = [0]*3
    for _ in range(limit):
        pc = cpu.pc
        if handler and pc == 0xe459:
            back(handler.sio(m))
        elif pc == 0xe456 and cpu.x == 0:  # substitute editor only
            cmd, buf, length = m[0x342], word(0x344), word(0x348)
            if cmd == 5:
                line = next(lines, None)
                if line is None:
                    return screen.replace(b'\x9b', b'\n').decode('latin1'), output, calls
                raw = line.encode()+b'\x9b'
                assert len(raw) <= length
                m[buf:buf+len(raw)] = raw
                put(0x348, len(raw))
            elif cmd in (9, 11):
                screen.extend(m[buf:buf+length] if length else [cpu.a])
            m[0x343] = 1
            back()
        elif pc == 0x1103:
            screen.append(cpu.a)
            back()
        elif 0x1150 <= pc <= 0x1155:  # mock device vectors after real CIO
            cmd, addr = m[0x22], 0x340+m[0x2e]
            if pc == 0x1152:
                value = next(source, None)
                if value is None:
                    back(136)
                    continue
                cpu.a = value
            elif pc == 0x1153:
                output.append(cpu.a)
            elif pc in (0x1150, 0x1155):
                buf = word(0x24)
                if cmd == 37:
                    point = m[addr+12:addr+15]
                if cmd == 38:
                    m[addr+12:addr+15] = point if note is None else note
                calls.append((cmd, m[0x2a:0x2c], word(0x28), bytes(m[buf:buf+256]),
                              bytes(m[addr+12:addr+15])))
                if cmd == 95:
                    back(144)
                    continue
            back()
        else:
            cpu.step()
    raise RuntimeError(f"Instruction limit at {cpu.pc:04x}")


def check_position(setup, low, high, radix):
    # Seed a recognizable position so a rejected POINT cannot look like a
    # successful NOTE. Read IOCB 1 before NOTE can overwrite its AUX bytes.
    program = f'''10 OPEN #1,12,0,"Q:books"
20 R=4660:B=86:POINT #1,R,B
30 TRAP 150
{setup}
130 POINT #1,R,B
140 GOTO 160
150 E=PEEK(195)
160 PRINT "ARGS=";R;"/";B;" ERR=";E
170 PRINT "AUX=";PEEK(860);"/";PEEK(861);"/";PEEK(862)
180 R=0:B=0:NOTE #1,R,B
190 PRINT "NOTE=";R;"/";B;" N=";R+B*{radix}
RUN'''
    text, _, calls = run(program)
    error = 3 if low < 0 else 0
    seed = bytes.fromhex('34 12 56')
    expected = seed if error else bytes([low & 255, low >> 8, high & 255])
    events = [(call[0], call[4]) for call in calls if call[0] in (37, 38)]
    assert events == [(37, seed)] + ([] if error else [(37, expected)]) + [(38, expected)], (events, text)
    r = int.from_bytes(expected[:2], 'little')
    b = expected[2]
    for line in (f'ARGS={low}/{high} ERR={error}',
                 'AUX=' + '/'.join(map(str, expected)),
                 f'NOTE={r}/{b} N={r+b*radix}'):
        assert line in text.splitlines(), (line, text)
    print(radix, setup.splitlines()[0], low, high, 'error', error,
          'IOCB', expected.hex(' '), 'NOTE', r, b, 'decoded', r+b*radix)


def point_boundaries():
    for low, high in [(-32768,0), (-32767,0), (-1,0), (-32768,1), (-1,255)]:
        check_position(f'90 R={low}:B={high}', low, high, 65536)
        # Independent NOTE-only control with the requested two's-complement bits.
        raw = list(low.to_bytes(2, 'little', signed=True)) + [high]
        text, _, _ = run('OPEN #1,12,0,"Q:books"\nNOTE #1,R,B\nPRINT R;"/";B', raw)
        assert f'{low+65536}/{high}' in text.splitlines(), text
        print('injected NOTE', raw, low+65536, high)

    for radix in (65536, 32768):
        for n in (0, 1, 32767, 32768, 32769, 65535, 65536, 65537, 98303,
                  98304, 1000000, 8355839, 8355840, 8388607, 8388608,
                  8388609, 16744447, 16744448, 16777215):
            high, low = divmod(n, radix)
            # Include B=256 to check overflow and aliasing at the 23-bit limit.
            if high > 256:
                continue
            setup = f'90 N={n}\n100 B=INT(N/{radix})\n110 R=N-B*{radix}'
            if radix == 65536:
                setup += '\n120 IF R>32767 THEN R=R-65536'
                if low > 32767:
                    low -= 65536
            check_position(setup, low, high, radix)


if __name__ == '__main__':
    basic = rom(sys.argv[1], 8192, 0x7d684184)
    osrom = rom(sys.argv[2], 16384, 0x1f9cd270)
    point_boundaries()
    start = 'OPEN #1,12,33,"Q:books"\n'
    for low, high, error in [(0,0,0), (1,0,0), (32767,0,0), (32768,0,7),
                             (65535,0,7), (0,1,0), (16960,15,0), (1,255,0), (65536,0,3)]:
        text, _, calls = run(start+f'R={low}:B={high}\nPOINT #1,R,B\nNOTE #1,R,B\nPRINT R;"/";B')
        assert (37 in [x[0] for x in calls]) == (error == 0)
        assert (f'ERROR-   {error}' if error else f'{low}/{high}') in text, text
        print(low, high, f'error {error}' if error else 'round trip')
    assert '65535/255' in run(start+'NOTE #1,R,B\nPRINT R;"/";B', [255]*3)[0]
    assert 'ERROR-   POINT' in run(start+'POINT #1,16960,15')[0]
    for code in range(64, 96):
        text, _, calls = run(start+f'XIO {code},#1,200,255,"Q:arg"')
        assert calls[0][1] == [12, 33]
        assert calls[-1][:3] == (code, [200,255], 255)
        assert calls[-1][3].startswith(b'Q:arg\x9b')
    _, out, calls = run('''10 OPEN #1,12,0,"Q:books"
20 DIM S$(400):S$="Q:X":S$(303)="X":S$(4)=S$(3)
30 XIO 64,#1,1,0,S$
40 PRINT #1;"ABC";:PUT #1,155
RUN''')
    assert calls[-1][3] == b'Q:'+b'X'*253+b'\x9b' and out == b'ABC\x9b'
    text, _, _ = run('''10 DIM T$(40),A$(40)
20 OPEN #1,12,33,"Q:books"
30 INPUT #1;T$,A$,P
40 PRINT "FIELD=";T$;"|";A$;"|";P
50 FOR I=1 TO 10:GET #1,B:NEXT I
60 INPUT #1;T$
70 PRINT "LEN=";LEN(T$)
80 INPUT #1;T$:PRINT "NEXT=";T$
90 TRAP 120:INPUT #1;T$:END
120 PRINT "EOF=";PEEK(195):TRAP 160
130 XIO 95,#1,200,255,"Q:arg"
140 END
160 PRINT "ERR=";PEEK(195)
170 CLOSE #1
RUN''')
    assert all(s in text for s in ('FIELD=Dan, Brown|Book|12.34', 'LEN=0', 'NEXT=NEXT', 'EOF=136', 'ERR=144')), text
    print(text)
    for base in (0x2000, 0x3300):
        print(hex(base), run('PRINT FRE(0)', memlo=base)[0].strip())
