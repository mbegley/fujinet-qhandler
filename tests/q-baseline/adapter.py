"""Exercise the real CIOV entry with the existing PC service and ROM bootstrap."""
import json
from pathlib import Path
import struct
import sys
import time

from cases import CASES

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tests/q-cio-m1'))
import rom_test as rom


def encode(row):
    result = bytearray(struct.pack('<H',len(row)))
    for v in row:
        tag = (type(None),int,float,str,bytes).index(type(v))
        data = (b'' if v is None else struct.pack('<q',v) if tag==1 else
                struct.pack('<d',v) if tag==2 else v.encode() if tag==3 else v)
        result.extend(struct.pack('<BI',tag,len(data))+data)
    return bytes(result)


class Test(rom.Handler):
    case = 'install'

    def sio(self,m):
        cmd, direction, addr, timeout, size, aux = struct.unpack('<BBHHHH',bytes(m[770:780]))
        before = bytes(m[addr:addr+size]) if direction==128 else None
        status = super().sio(m)
        payload = before if before is not None else bytes(m[addr:addr+size])
        print(json.dumps([self.case,chr(cmd),direction,timeout,size,aux,status,payload.hex()]),
              file=packets,flush=True)
        return status

    def install(self,cpu):
        super().install(cpu)
        self.cpu = cpu
        self.m = cpu.memory
        if '--properties' in sys.argv:
            self.properties()
        elif '--paths' in sys.argv:
            self.paths()
        elif '--names' in sys.argv:
            self.names()
        elif '--masks' in sys.argv:
            self.masks()
        else:
            self.rows()

    slot = 1

    def cio(self, cmd, data=b'', n=None, aux=None, status=1, want=None, slot=None):
        slot = slot or self.slot
        base = 0x340+16*slot
        m,cpu = self.m,self.cpu
        n = len(data) if n is None else n
        m[base+2] = cmd
        m[base+4:base+6] = [0,80]
        m[base+8:base+10] = n.to_bytes(2,'little')
        if aux is not None:
            m[base+10:base+12] = aux
        m[0x5000:0x5000+len(data)] = data
        m[0x4fff] = m[0x5000+max(n,len(data))] = 0xa5
        sp = low = cpu.sp
        cpu.x,cpu.pc = 16*slot,0xe456
        cpu.stPushWord(0x1233)
        cycles = cpu.processorCycles
        self.events = []
        for steps in range(2000000):
            low = min(low,cpu.sp)
            if cpu.pc == 0x1234:
                break
            if cpu.pc == 0xe459:
                t = time.perf_counter_ns()
                cpu.y = self.sio(m)
                self.events.append([chr(m[770]),cpu.WordAt(776),time.perf_counter_ns()-t])
                cpu.pc = cpu.stPopWord()+1
            else:
                cpu.step()
        count = cpu.WordAt(base+8)
        out = bytes(m[0x5000:0x5000+count]) if cmd in (5,7) else b''
        record = dict(case=self.case,slot=slot,cmd=cmd,aux=aux,request=n,input=data.hex(),
                      status=cpu.y,count=count,output=out.hex(),dvstat=m[746:750] if cmd==13 else None)
        print(json.dumps(record),file=trace,flush=True)
        print(json.dumps([self.case,cmd,steps,cpu.processorCycles-cycles,sp-low,self.events]),file=metrics)
        assert cpu.pc==0x1234 and cpu.sp==sp and m[0x4fff]==m[0x5000+max(n,len(data))]==165,record
        assert cpu.y==status and (want is None or out==want),(record,status,want)
        return out

    def config(self, mask):
        self.cio(70,b'Q:\x9b',aux=[1,0])
        self.cio(5,n=12,want=str(mask).encode()+b'\x9b')

    def names(self):
        for access in range(256):
            self.case = f'aux1/{access}'
            self.cio(3,b'Q:books\x9b',aux=[access,0],status=1 if access==12 else 132)
            if access==12:
                self.cio(12)
        for prefix in (b'Q:',b'Q1:'):
            for name,error in [(b'Books',1),(b'../books',170),(b'a'*16,170),(b'a'*17,132),(b'',170)]:
                path = prefix+name+b'\x9b'
                self.case = f'name/{path.hex()}'
                self.cio(3,path,aux=[12,0],status=error)
                if error==1:
                    self.cio(12)
                if not name:
                    for count in (0,20):
                        self.cio(3,path,n=count,aux=[12,0],status=error)
                    self.cio(3,path,n=len(path)-1,aux=[12,0],status=132)

    def masks(self):
        for alias,allowed in [('books',63),('@system',2),('@errors',2),('@catalog',35)]:
            for mask in range(256):
                self.case = f'open/{alias}/{mask}'
                ok = not mask & ~allowed and mask & 40 != 40
                self.cio(3,f'Q:{alias}'.encode()+b'\x9b',aux=[12,mask],status=1 if ok else 146)
                if ok:
                    if alias=='books':
                        self.config(mask)
                    self.cio(12)
        for access in (0,2):
            current = access
            self.case = f'access/{access}'
            self.cio(3,b'Q1:BOOKS\x9b',aux=[12,access])
            for mask in range(256):
                self.case = f'config/{access}/{mask}'
                error = 146 if mask>=64 or mask&40==40 else 135 if mask&2 and not access else 1
                self.cio(70,b'Q:\x9b',aux=[2,mask],status=error)
                if error==1:
                    current = mask|access
                self.config(current)
            self.cio(12)

    def properties(self):
        def meta(category,prop,want,suffix=''):
            self.case = f'meta/{category}/{prop}/{suffix}'
            self.cio(69,b'Q:'+suffix.encode()+b'\x9b',aux=[category,prop])
            for value in want if isinstance(want,list) else [want]:
                self.cio(5,n=255,want=str(value).encode()+b'\x9b')

        unknown = r'\N'
        self.case = 'missing'
        self.cio(3,b'Q:missing\x9b',aux=[12,0],status=170)
        # Failed OPEN information is indexed by the failed slot.
        self.cio(3,b'Q:@errors\x9b',aux=[12,0],slot=2)
        self.slot = 2
        summary = 'Database unavailable. Check the configured alias.'
        for prop,value in enumerate(['MISSING_DB',170,summary,unknown,unknown,1,1,0,0,
                                     r'\N,\N,MISSING_DB,'+summary],1):
            meta(9,prop,value,'1,i=1' if prop==10 else '1')
        self.cio(12)
        self.slot = 1
        self.case = 'inspect'
        self.cio(3,b'Q:books\x9b',aux=[12,2])
        for prop,value in enumerate([4096,16,4096,8192,8,0,*([unknown]*5),0,0,'FILE',
                                     4096,4096,16,2097152,None,8,32,8192,3600000],1):
            if value is not None:
                meta(7,prop,value)
        for prop,value in enumerate([3,0,'1.0.0','1.18.0'],2):
            meta(8,prop,value)
        for feature in range(49):
            meta(8,1,int(feature not in (19,48)),f'f={feature}')
        meta(6,3,0)
        self.case = 'declarations'
        self.cio(11,b'SELECT title AS T FROM books WHERE id=1\x9b')
        meta(2,1,1)
        meta(2,2,len('Da Vinci Code,The'),'r=1')
        meta(2,5,1,'r=1')
        meta(3,2,[1,0,'T'],'s=1,n=1')
        meta(3,6,'TEXT','c=1')
        meta(3,8,unknown,'c=1')
        for prop,value in [(3,unknown),(7,0),(8,0)]:
            meta(5,prop,value,'d=2')
        for cat,maximum in enumerate([12,7,18,10,10,7,23,6],1):
            for prop in (0,maximum+1,255):
                self.case = f'reserved/{cat}/{prop}'
                self.cio(69,b'Q:\x9b',aux=[cat,prop],status=146)
        self.cio(12)

    def paths(self):
        eol = bytes([155])
        q = b'Q:'+eol
        for iteration in range(3):
            self.case = f'paths/{iteration}'
            self.cio(3,b'Q:books'+eol,aux=[12,2])
            for b in b'SELECT ':
                self.cio(11,bytes([b]))
            self.cio(11,b"printf('%0300d',1) UNION ALL SELECT 'B' ORDER BY 1"+eol)
            self.cio(7,n=1,want=b'0')
            self.cio(7,n=1,want=b'0')
            self.cio(69,q,aux=[1,1])
            self.cio(5,n=8,want=b'2'+eol)
            self.cio(7,n=299,want=b'0'*297+b'1'+eol)
            self.cio(64,q,aux=[3,0])
            self.cio(5,n=10,want=b'B'+eol)
            self.cio(70,q,aux=[2,6])
            self.cio(11,b'SELECT 42'+eol)
            self.cio(73,q,aux=[0,0])
            self.cio(13)
            assert self.m[746]==2
            self.cio(5,n=8,want=b'42'+eol)
            self.cio(12)

    def rows(self):
        for name,sql,expected in CASES:
            self.case = name
            self.cio(3,b'Q:books\x9b',aux=[12,9])
            self.cio(11,sql.encode()+b'\x9b')
            if name=='duplicates':
                from collections import Counter
                actual = []
                for row in expected:
                    header = self.cio(7,n=7)
                    size = int.from_bytes(header[3:7],'little')
                    assert size in (1,8),header
                    actual.append(header+self.cio(7,n=size))
                assert Counter(actual)==Counter(map(encode,expected)),actual
            else:
                for row in expected:
                    wire = encode(row)
                    self.cio(7,n=len(wire),want=wire)
                    self.cio(13)
                    assert self.m[747]&192==192,self.m[746:750]
            for _ in range(2):
                self.cio(7,n=1,status=136,want=b'')
            self.cio(12)


def exercise(catalog,pid):
    rom.probe.run('',handler=Test())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    rom.exercise = exercise
    with open('wire.jsonl','w') as packets, open('cio.jsonl','w') as trace, open('metrics.jsonl','w') as metrics:
        rom.main()
