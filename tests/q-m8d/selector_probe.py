"""Exercise real selector assembly up to request. Stub acceptance, never SQL."""
import re
from pathlib import Path
from py65.devices.mpu6502 import MPU

import sys

if not __debug__:
    raise SystemExit("assertions required")
root = Path(sys.argv[1]).resolve()
def load(folder):
    labels = {}
    for line in (folder/'resident.lst').read_text().splitlines():
        match = re.match(r'^([0-9A-F]{6})r 1 .{14}([A-Za-z_]\w*):', line)
        if match:
            labels[match[2]] = 0x4000 + int(match[1], 16)
    return labels, (folder/'resident.bin').read_bytes()

def exercise(build, op, data, action=0, terminated=True):
    labels,image = build
    cpu = MPU()
    m = cpu.memory
    m[0x4000:0x4000+len(image)] = image
    m[0x22] = op
    m[0x2a] = action
    path = b'Q:'+data+bytes([155])
    m[0x24:0x26] = [0,0x70]
    m[0x7000:0x7000+len(path)] = path
    m[0x28] = len(path) - int(not terminated)
    m[labels['active']] = 32
    m[labels['record']:labels['record']+3] = [1,2,3]
    cpu.pc = labels['selection']
    cpu.stPushWord(0x60f)
    requests = []
    for steps in range(30000):
        if cpu.pc == labels['request']:
            start = labels['frame']+32
            requests.append((cpu.a, bytes(m[start:start+cpu.x])))
            cpu.y = 1
            cpu.p &= ~cpu.NEGATIVE
            cpu.pc = cpu.stPopWord()+1
        elif cpu.pc in (labels['park'], labels['selectedrow'], labels['invalid']):
            return requests, steps, cpu.processorCycles, cpu.pc
        else:
            cpu.step()
    raise AssertionError('no exit')

old = load(root.parent/'c/link')
new = load(root/'combined/link')
for op in (66,67):
    for action in (0,1):
        desc = bytes([1,2,3,0,action,0])
        for n in range(253):
            data = b'a'*n
            a,b = [exercise(build,op,data,action) for build in (old,new)]
            parts = [(68,data[i:i+224]) for i in range(0,n,224)]
            assert a[0] == parts+[(op,desc)]
            tail = b''
            if parts and len(parts[-1][1])<=218:
                tail = parts.pop()[1]
            assert b[0] == parts+[(op,tail+desc)]
            for result,build in [(a,old),(b,new)]:
                assert result[3] == build[0]['selectedrow' if action else 'park']
            if op==66 and not action and n in (0,1,217,218,219,223,224,225,252):
                print(n, *[(r[1],r[2],2*len(r[0]),sum(96+len(x) for _,x in r[0])) for r in (a,b)])
        for data,term in [(b'bad\x1f',True),(b'a'*252,False),(b'\x7f',True)]:
            for build in (old,new):
                result = exercise(build,op,data,action,term)
                assert not result[0] and result[3]==build[0]['invalid']
