"""Offline only. Consume existing raw M8d-2 transcripts, never contact a service."""
import json
import os
from pathlib import Path
import struct
import sys

from types import ModuleType
sys.modules["loopback"] = ModuleType("loopback")
if not __debug__:
    raise SystemExit("assertions required")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'q-baseline'))
import adapter
from adapter import rom
from windows import Windows

build, raw = (Path(arg).resolve() for arg in sys.argv[1:3])
cases = sys.argv[3:] or ['paths', 'windows', 'names', 'properties', 'rows', 'masks']
rom.probe.basic = rom.probe.rom(raw/'assets/ATARIBAS.ROM', 8192, 0x7d684184)
rom.probe.osrom = rom.probe.rom(raw/'assets/ATARIXL.ROM', 16384, 0x1f9cd270)


def refusal(device, cmd, aux, size):
    assert (device, cmd, aux, size) == (121, 72, 0, 32)
    return b'QD\x03'+bytes(9)+bytes([1,32,0,1])+b'NEED Q PROFILE 1'


rom.loopback.sio = refusal


class Recorded:
    def sio(self, m):
        dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack('<BBBBHHHH', bytes(m[768:780]))
        packet = next(self.packets)
        assert (dev, unit) == (121, 1)
        assert packet[:6] == [self.case, chr(cmd), direction, timeout, size, aux], packet[:6]
        self.calls.append(chr(cmd))
        data = bytes.fromhex(packet[7])
        assert len(data) == size
        if direction == 128:
            assert bytes(m[addr:addr+size]) == data, packet[:6]
        else:
            assert direction == 64
            if cmd == ord('Y') and build.name in ('C','D'):
                assert data[22:24]+data[26:28]+data[29:30]+data[31:32] == bytes(6)
                data = data[:22]+data[24:26]+data[28:29]+data[30:31]+bytes(6)+data[32:]
            m[addr:addr+size] = data
        m[771] = packet[6]
        return packet[6]


os.chdir(build/'link')
for case in cases:
    folder = raw/'windowsA' if case == 'windows' else raw/'coreA'/case
    sys.argv[1:] = ['--'+case]
    test = type('Replay', (Recorded, Windows if case == 'windows' else adapter.Test), {})()
    test.packets = iter(map(json.loads, (folder/'wire.jsonl').read_text().splitlines()))
    output = build/case
    output.mkdir()
    with (open(output/'cio.jsonl','x') as adapter.trace,
          open(output/'metrics.jsonl','x') as adapter.metrics):
        rom.probe.run('', handler=test)
    assert next(test.packets,None) is None
    assert (output/'cio.jsonl').read_bytes() == (folder/'cio.jsonl').read_bytes()
    rows = list(map(json.loads, (output/'metrics.jsonl').read_text().splitlines()))
    print(build.name, case, len(rows), len(test.calls), 'stack', max(row[4] for row in rows), flush=True)
