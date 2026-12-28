"""Wire 2.0 selector traffic on a real ROM and the pinned PC service."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'q-baseline'))
import adapter
from adapter import rom


class Selectors(adapter.Test):
    def install(self, cpu):
        rom.Handler.install(self, cpu)
        self.cpu, self.m = cpu, cpu.memory
        self.case = 'setup'
        self.cio(3, b'Q:books\x9b', aux=[12, 2])
        self.cio(11, b"SELECT 'abc' AS x\x9b")
        self.cio(7, n=1, want=b'a')
        for size in (1, 217, 218, 219, 223, 224, 225, 252):
            self.case = f'select/{size}'
            suffix = b'x' if size == 1 else b'#' + b'0'*(size-2) + b'1'
            self.cio(66 if size == 1 else 67, b'Q:'+suffix+b'\x9b', aux=[0, 0])
            calls = [event[0] for event in self.events if event[0] != 'U']
            assert calls == ['T'] * (2 if size <= 224 else 3)
            print(size, ''.join(event[0] for event in self.events),
                  sum(event[1] for event in self.events),
                  round(sum(event[2] for event in self.events)/1e6, 2))
            self.cio(7, n=4, want=b'abc\x9b')
        self.cio(7, n=3, want=b'bc\x9b')
        self.cio(12)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    rom.exercise = lambda catalog, pid: rom.probe.run('', handler=Selectors())
    with (open('wire.jsonl', 'x') as adapter.packets,
          open('cio.jsonl', 'x') as adapter.trace,
          open('metrics.jsonl', 'x') as adapter.metrics):
        rom.main()
