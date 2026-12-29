"""Summarize offline measurements without preserving any application data."""
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
variants = ('base', 'A', 'C', 'D', 'same', 'fast')


def metrics(folder, case):
    return [json.loads(line) for line in (root/folder/case/'metrics.jsonl').read_text().splitlines()]


def table(title, header, rows):
    print('\n##', title+'\n')
    print('|', ' | '.join(header), '|')
    print('|'+'---|'*len(header))
    for row in rows:
        print('|', ' | '.join(map(str, row)), '|')


def costs(rows):
    return f'{sum(r[2] for r in rows)}/{sum(r[3] for r in rows)}'


def traffic(rows):
    calls = [call for r in rows for call in r[-1]]
    return f'{len(calls)}/{sum(call[1] for call in calls)}'


def samples():
    paths = [metrics(v,'paths') for v in variants]
    keys = ('first - - - - - - stage submit cold hot META scalar resume NAV INPUT '
            'CONFIG async WAIT STATUS result CLOSE next').split()
    for i, key in enumerate(keys):
        if key != '-':
            yield [key, *[costs([rows[i]]) for rows in paths], traffic([paths[0][i]])]
    windows = [metrics(v,'windows') for v in variants]
    for i, name in [(1,'XIO 63'), (next(i for i,r in enumerate(windows[0]) if r[1]==7),'first window GET')]:
        yield [name, *[costs([rows[i]]) for rows in windows], traffic([windows[0][i]])]
    yield ['whole windows', *map(costs,windows), traffic(windows[0])]
    for base, *others in (paths, windows):
        for rows in others:
            assert [traffic([r]) for r in base] == [traffic([r]) for r in rows]


print('# Offline sample measurements')
print('\nFirst paths cycle and next OPEN. Steps/cycles exclude intercepted SIOV.'
      ' Last column counts calls/data bytes. Whole windows excludes installation.'
      ' No timing credit for simulated transport.')
table('ROM CIO replay', ['Path', *variants, 'Bus'], samples())
print('\n## Linked resident SHA-256 and boundaries\n')
print('Each resident includes 913 bytes of state. The listing starts at $4000.'
      ' Offsets and lengths below use hexadecimal and decimal respectively.\n')
print('```')
print(root.with_suffix('.log').read_text().strip())
print('```')
