"""Rev C release probes run by rom_test.py --release alongside block.xex."""
from pathlib import Path
import struct
import time


def check(probe, handler, root):
    class Measured(handler):
        def __init__(self):
            super().__init__()
            self.events = []

        def sio(self, mem):
            start = time.perf_counter()
            result = super().sio(mem)
            self.events.append((chr(mem[770]),mem[771],mem[776]+256*mem[777],
                                time.perf_counter()-start))
            return result

        def report(self, name):
            print(name, ''.join(e[0] for e in self.events), 'bytes',sum(e[2] for e in self.events),
                  'SIOV ms',round(1000*sum(e[3] for e in self.events),2))
            self.events.clear()

        def install(self, cpu):
            super().install(cpu)
            self.report('installation')

    class Native(Measured):
        def install(self, cpu):
            super().install(cpu)
            m = cpu.memory
            image = Path('block.xex').read_bytes()
            assert image[:2]==b'\xff\xff'
            pos = 2
            while pos < len(image):
                first,last = struct.unpack_from('<HH',image,pos)
                pos += 4
                assert (first,last)==(0x2e0,0x2e1) or 0x4000<=first<=last<0x5000
                m[first:last+1] = image[pos:pos+last-first+1]
                pos += last-first+1
            assert pos==len(image) and cpu.WordAt(0x2e0)==0x4000
            cpu.pc = 0x4000
            entry = low = cpu.sp
            cycles = cpu.processorCycles
            cpu.stPushWord(0x1233)
            for steps in range(500000):
                low = min(low,cpu.sp)
                if cpu.pc==0xe456 and cpu.x==0:
                    addr = cpu.WordAt(0x344)
                    message = bytes(m[addr:addr+32]).split(b'\x9b')[0]
                    assert message==b'BLOCK OK 136/10 RAW 3', (message,m[0x350:0x360],self.events)
                    cpu.pc = cpu.stPopWord()+1
                    assert cpu.pc==0x1234 and cpu.sp==entry
                    print(message,steps,'steps',cpu.processorCycles-cycles,'cycles',entry-low,'stack')
                    self.report('native')
                    return
                if cpu.pc==0xe459:
                    cpu.y = self.sio(m)
                    cpu.pc = cpu.stPopWord()+1
                else:
                    cpu.step()
            raise AssertionError('block client instruction limit')

    class Switched(Measured):
        def install(self, cpu):
            super().install(cpu)
            self.blocks(cpu)

        def measure(self, call):
            for ch in (1,2):
                call(3,b'Q:books\x9b',mode=2,channel=ch)
            self.report('two opens')
            call(11,b"SELECT '"+b'a'*300+b"'\x9b")
            self.report('301-byte result')
            assert call(7,length=17)==b'a'*17
            self.report('first 17')
            call(11,b'SELECT 9\x9b',channel=2)
            assert call(5,length=8,channel=2)==b'9\x9b'
            self.report('peer input')
            assert call(7,length=284)==b'a'*283+b'\x9b'
            self.report('remaining 284')
            call(12)
            call(12,channel=2)
            self.report('two closes')

    probe.run('',handler=Switched())
    probe.run('',handler=Native())
    guide = (root/'qhandler/README.md').read_text()
    program = guide.split('```basic\n',1)[1].split('```',1)[0]
    text,_,_ = probe.run(program+'RUN',handler=Measured(),limit=12000000)
    print(text,flush=True)
    assert 'ROWS 2 FIRST 1' in text and 'ERROR' not in text
    for source,expected in [(root/'examples/atari/q/demo.bas',['ROW=1,']),
                            (Path(__file__).with_name('release.bas'),
                             ['MEM 15104','NAV 1 2 1','ROWS 100','TRAP 144','SAVED 12.5','DONE 42'])]:
        client = Measured()
        text,_,_ = probe.run(source.read_text()+'RUN',handler=client,limit=12000000)
        print(text,flush=True)
        assert all(item in text for item in expected) and 'FAIL' not in text
        if source.name=='release.bas':
            assert 'STATE 2' in text or 'STATE 4' in text
        client.report(source.name)
