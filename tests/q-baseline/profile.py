"""Check wire 3 against a pinned wire 2 run, never change the wire 2 oracle."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import struct

from compare import compare, effects, exact, lines, negative, normalize

HERE = Path(__file__).parent
VERSIONS = {'meta/8/2/': (b'2\x9b', b'3\x9b'), 'meta/8/5/': (b'1.17.1\x9b', b'1.18.0\x9b')}


def expected_cio(records):
    for item in records:
        if item['case'] in VERSIONS and item['cmd'] == 5:
            old, new = VERSIONS[item['case']]
            assert item['output'] == old.hex() and item['count'] == len(new)
            item['output'] = new.hex()
        yield item


def expected_wire(records):
    # The pinned fixtures have one uninterrupted service and one login each.
    hello, start, terminal, first, *rest = normalize(records)
    assert [e[:2] for e in (hello, start, terminal)] == [['install', c] for c in 'HTU']
    assert first[1] == 'T' and bytes.fromhex(first[-1])[3] == 24
    case = first[0]
    challenge = (1).to_bytes(8, 'little')
    session = (2).to_bytes(8, 'little')
    profile = b'QD\x03\0' + challenge + bytes([1, 32, 1, 0]) + bytes(16)
    for label in ('install', case):
        yield [label, 'H', 64, 5, 32, 1, 1, profile.hex()]
    request = struct.pack('<BBBB8sIIIIHBB4H', 3, 0, 8, 1, challenge, 0, 1, 0, 8, 8, 3, 0, 1, 1, 18, 0)
    yield [case, 'T', 128, 5, 40, 40, 1, request.hex()]
    status = bytearray.fromhex(terminal[-1])
    assert status[4:12] == session and status[48:56] == challenge and status[30:32] == bytes([2, 0])
    status[0] = 3
    yield [case, 'U', 64, 5, 64, 8, 1, status.hex()]
    for event in (first, *rest):
        data = bytearray.fromhex(event[-1])
        assert event[1] in 'TUKY' and data[:2] == bytes([2, 0])
        data[0] = 3
        if event[1] == 'Y' and event[0] in VERSIONS:
            old, new = VERSIONS[event[0]]
            assert data[32:32+len(old)] == old
            data[32:32+len(old)] = new
        yield event[:-1] + [data.hex()]


def checked_wire(before, after):
    # Check raw startup BUSY too, before the historical polling rule runs.
    assert after[0][1] == after[1][1] == 'H' and after[2][1] == 'T'
    request = bytes.fromhex(after[2][-1])
    for event in after[3:]:
        data = bytes.fromhex(event[-1])
        if event[1] != 'U' or data[30] != 1:
            break
        assert event[:-1] == [after[2][0], 'U', 64, 5, 64, 8, 1]
        assert data[:30] == request[:30] and data[31] == data[60] == 0
    return exact('wire 3', expected_wire(iter(before)), normalize(iter(after)))


def perturb(before, after):
    terminal = next(i for i in range(3, len(after)) if bytes.fromhex(after[i][-1])[30] != 1)
    for index, byte in ((0, 12), (1, 4), (2, 32), (terminal, 48), (terminal+1, 0)):
        damaged = deepcopy(after)
        frame = bytearray.fromhex(damaged[index][-1])
        frame[byte] ^= 1
        damaged[index][-1] = frame.hex()
        try:
            checked_wire(before, damaged)
        except (AssertionError, ValueError):
            continue
        raise AssertionError((index, byte))


def check(reference, candidate, windows=False):
    result = {}
    if windows:
        cases = ('',)
    else:
        original = json.loads((HERE/'core.json').read_text())
        exact('historical', [original], [compare(reference, reference)])
        cases = ('names', 'masks', 'rows', 'paths', 'properties', 'faults')
        result['write_test.price'] = exact('database', effects(reference), effects(candidate))
    for case in cases:
        a, b = reference/case, candidate/case
        key = case or 'windows'
        result[key+'/cio'] = exact(key, expected_cio(lines(a/'cio.jsonl')), lines(b/'cio.jsonl'))
        if case != 'faults':
            before, after = list(lines(a/'wire.jsonl')), list(lines(b/'wire.jsonl'))
            result[key+'/wire'] = checked_wire(before, after)
            if case == 'paths':
                perturb(before, after)
    return result


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    parser = argparse.ArgumentParser()
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--windows', action='store_true')
    parser.add_argument('--check', type=Path)
    args = parser.parse_args()
    negative()
    table = check(args.reference, args.candidate, args.windows)
    if args.check:
        exact('profile digests', [json.loads(args.check.read_text())], [table])
    print(json.dumps(table, indent=2, sort_keys=True))
