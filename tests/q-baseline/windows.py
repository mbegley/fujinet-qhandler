"""Additive CIOV comparison, separate from the immutable M8a core."""
from pathlib import Path
import sys

import adapter
from adapter import rom
from compare import exact, lines, normalize


class Windows(adapter.Test):
    slot = 0

    def install(self, cpu):
        rom.Handler.install(self, cpu)
        self.cpu, self.m = cpu, cpu.memory
        editor = self.m[0x340:0x350]
        self.m[0x340] = 255
        path = b'Q:\x9b'
        for cycle in range(2):
            self.case = f'windows/{cycle}'
            for slot in range(8):
                if slot == 7:
                    self.cio(3, b'Q:missing\x9b', aux=[12, 2], status=170, slot=slot)
                self.cio(3, b'Q:books\x9b', aux=[12, 2], slot=slot)
                for cmd, status in ((63, 132), (82, 146), (87, 146), (88, 132), (255, 132)):
                    self.cio(cmd, path, aux=[0, 0], status=status, slot=slot)
                    assert not self.events
                self.cio(11, b"SELECT 'ab", slot=slot)
            for slot in reversed(range(8)):
                self.cio(11, f'{slot}xyz'.encode()+b"'\x9b", slot=slot)
                self.cio(7, n=1, want=b'a', slot=slot)
                self.cio(81, path, aux=[1, 0], slot=slot)
                self.cio(82, path, aux=[5, 0], slot=slot)
                self.cio(7, n=2, want=b'ab', slot=slot)
                self.cio(69, path, aux=[3, 12], slot=slot)
                self.cio(7, n=1, want=b'4', slot=slot)
            for slot in range(8):
                self.cio(7, n=1, want=b'\x9b', slot=slot)
                self.cio(7, n=3, want=f'{slot}xy'.encode(), slot=slot)
                self.cio(84, path, aux=[0, 0], slot=slot)
                self.cio(5, n=8, want=b'5\x9b', slot=slot)
                self.cio(87, path, aux=[0, 0], slot=slot)
                self.cio(7, n=6, want=f'b{slot}xyz'.encode()+b'\x9b', slot=slot)
                self.cio(12, slot=slot)
        self.m[0x340:0x350] = editor


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    if sys.argv[1] == '--compare':
        for stream in ('cio.jsonl', 'wire.jsonl'):
            pair = [lines(Path(folder)/stream) for folder in sys.argv[2:]]
            if stream == 'wire.jsonl':
                pair = map(normalize, pair)
            print(stream, exact(stream, *pair))
    else:
        rom.exercise = lambda catalog, pid: rom.probe.run('', handler=Windows())
        with (open('wire.jsonl', 'w') as adapter.packets,
              open('cio.jsonl', 'w') as adapter.trace,
              open('metrics.jsonl', 'w') as adapter.metrics):
            rom.main()
