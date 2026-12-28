"""Bounded startup experiment against synthetic packets, never a service."""
from pathlib import Path
from py65.devices.mpu6502 import MPU
import struct
import sys

base = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(base.parent/'c/src/tests/q-cio-m1'))
from install_bounds import exercise
if not __debug__:
    raise SystemExit("assertions required")
image = (base/'profile/link/QHANDLER.XEX').read_bytes()
h = b'QD\x03\x00\x01\x20\x01\x00' + b'12345678' + bytes(16)
refusal = b'QD\x03\x00\x01\x20\x00\x01' + bytes(8) + b'MISSING PROFILE '
t = struct.pack('<BBBB8sIIIIHBB4H',3,0,8,1,h[8:16],0,1,0,8,8,3,0,1,1,18,0)
u = bytearray(64)
u[:20] = t[:20]
u[4:12] = b'87654321'
u[24] = 8
u[28:34] = bytes([32,0,2,0,16,2])
u[48:56] = h[8:16]
u[60:64] = bytes([1,0,60,0])
events = [['install',cmd,d,5,len(buf),aux,1,buf.hex()] for cmd,d,buf,aux in
          [('H',64,h,1),('T',128,t,40),('U',64,u,8)]]
for bottom in (*range(0x700,0x4500,256),0x1c6c,0x43ff,0x4401,0x4500):
    exercise(image,events,bottom,27,bottom<=0x4400)
print('profile relocation passed')


def warm_refusal(cpu):
    # Destroy staging, run DOSINI, then call the registered OPEN vector.
    m = cpu.memory
    m[0x6000:0xa000] = [0] * 0x4000
    m[0x600] = 0x60
    m[0x31a:0x31d] = [0] * 3
    cpu.pc = cpu.WordAt(12)
    cpu.stPushWord(0x60f)
    for _ in range(2000):
        if cpu.pc == 0x610:
            break
        cpu.step()
    assert cpu.pc == 0x610 and cpu.sp == 255 and m[0x31a] == 81
    cpu.pc = cpu.WordAt(cpu.WordAt(0x31b)) + 1
    cpu.stPushWord(0x60f)
    m[0x24:0x26] = [0, 0x70]
    m[0x28:0x2c] = [8, 0, 12, 2]
    m[0x2e] = 16
    m[0x7000:0x7008] = b'Q:books\x9b'
    calls = 0
    for _ in range(20000):
        if cpu.pc == 0x610:
            assert cpu.sp == 255 and cpu.y == 146 and calls == 1
            assert m[0x350] == 255 and m[0x300:0x30c] == list(range(12))
            return
        assert cpu.pc != 0xe456
        if cpu.pc == 0xe459:
            assert m[770] == ord('H') and cpu.WordAt(778) == 1
            addr = cpu.WordAt(772)
            m[addr:addr+32] = refusal
            m[771] = cpu.y = 1
            calls += 1
            cpu.pc = cpu.stPopWord() + 1
        else:
            cpu.step()
    raise AssertionError('warm OPEN timeout')


def run(hello=h, response=u, success=False, drop=None):
    cpu=MPU()
    m=cpu.memory
    m[12:14]=[0,6]
    m[0x2e5:0x2e9]=struct.pack('<HH',0x9c20,0x1c6c)
    m[0x340:0x350]=range(16)
    m[0x300:0x30c]=range(12)
    pos=2
    while pos<len(image):
        a,b=struct.unpack_from('<HH',image,pos)
        pos+=4
        m[a:b+1]=image[pos:pos+b+1-a]
        pos+=b+1-a
    texts=[]
    calls=''
    cpu.pc=0x6000
    low=cpu.sp
    cpu.stPushWord(0x60f)
    for i in range(200000):
        low=min(low,cpu.sp)
        if cpu.pc==0x610:
            assert cpu.sp==255 and m[0x340:0x350]==list(range(16)) and m[768:780]==list(range(12))
            assert len(texts)==2 and all(32<=v<=126 for row in texts for v in row)
            if success:
                assert cpu.y==1 and calls=='HTU' and m[0x31a]==81 and cpu.WordAt(0x2e7)==14336
            else:
                assert cpu.y>=128 and not any(m[0x31a:0x33e]) and cpu.WordAt(12)==0x600 and cpu.WordAt(0x2e7)==7276
            metrics = texts[-1], calls, i, cpu.processorCycles, 255-low
            if success:
                warm_refusal(cpu)
            return metrics
        if cpu.pc==0xe459:
            cmd=chr(m[770])
            calls+=cmd
            data={'H':hello,'T':t,'U':response}[cmd]
            addr=cpu.WordAt(772)
            assert cpu.WordAt(776)==len(data) and cpu.WordAt(778)==dict(H=1,T=40,U=8)[cmd]
            if cmd=='T':
                assert bytes(m[addr:addr+40])==t
            elif cmd!=drop:
                m[addr:addr+len(data)]=data
            m[771]=cpu.y=138 if cmd==drop else 1
        elif cpu.pc==0xe456:
            addr=cpu.WordAt(0x344)
            line=bytes(m[addr:addr+40])
            assert 155 in line
            texts.append(line.split(b'\x9b')[0])
            cpu.y=1
        else:
            cpu.step()
            continue
        cpu.pc=cpu.stPopWord()+1
    raise AssertionError('timeout')
print('match',run(success=True))
print('refuse',run(refusal))
assert run(refusal)[:2]==(refusal[16:],'H')
for byte in range(256):
    msg=refusal[:16]+bytes([byte])+refusal[17:]
    assert (run(msg)[0]==msg[16:])==(32<=byte<=126)
for i in [*range(8),*range(16,32)]:
    bad=bytearray(h)
    bad[i]^=1
    assert run(bad)[1]=='H'
assert run(h[:8]+bytes(24))[1]=='H'
for i in [0,1,2,3,*range(12,20),28,29,31,*range(48,56)]:
    bad=bytearray(u)
    bad[i]^=1
    assert run(response=bad)[1]=='HTU'
for token in [bytes(8),h[8:16]]:
    assert run(response=u[:4]+token+u[12:])[1]=='HTU'
for cmd in 'HTU':
    result = run(drop=cmd)
    assert result[1] == dict(H='HH', T='HTT', U='HTUU')[cmd]
    print('lost', cmd, result)
print('negative startup checks passed')
