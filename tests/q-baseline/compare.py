"""Read-only comparison of core runs. Emit digests only after exact comparison."""
from hashlib import sha256
from itertools import zip_longest
from pathlib import Path
import argparse
import json
import re


def lines(path):
    with path.open() as source:
        for line in source:
            yield json.loads(line)


def normalize(events):
    tokens = {bytes(8):0}
    pending = None
    for event in events:
        case,cmd,direction,timeout,size,aux,status,raw = event
        data = bytearray.fromhex(raw)
        if len(data)!=size or cmd not in 'HTUKY' or status!=1:
            raise ValueError(event)
        for pos in ([4,48] if cmd=='U' else [4]):
            token = bytes(data[pos:pos+8])
            data[pos:pos+8] = tokens.setdefault(token,len(tokens)).to_bytes(8,'little')
        # These core scenarios never intentionally delay a worker or inject a fault.
        # A BUSY sample may only precede a matching terminal response.
        if pending is not None and (cmd!='U' or pending!=(event[:-1],data[:20])):
            raise ValueError(('unresolved busy',pending,event))
        if cmd=='U' and data[30]==1:
            pending = (event[:-1],data[:20])
            continue
        pending = None
        yield event[:-1]+[data.hex()]
    if pending:
        raise ValueError(('missing terminal response',pending))


def exact(label,a,b):
    digest = sha256()
    count = 0
    for count,(x,y) in enumerate(zip_longest(a,b),1):
        if x!=y:
            raise AssertionError((label,count,'expected',x,'actual',y))
        digest.update((json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode())
    if not count:
        raise ValueError(('empty',label))
    return dict(events=count,sha256=digest.hexdigest())


def effects(folder):
    # recovery.py reads write_test independently after each mutation.
    sequence = []
    for line in (folder/'faults/test.log').read_text().splitlines():
        if re.match(r'^(?:[TUK] (?:before|after)|exhausted [TK]|(?:sync )?invalid U|warm )',line):
            label = line.split('[')[0].strip()
            sequence.append([label,'INTEGER',int(line.split()[-1])])
    expected = list(range(7,15))+[14]+list(range(15,30))+[29]
    exact('write_test.price',[x[2] for x in sequence],expected)
    return sequence


def compare(left,right):
    table = {}
    for case in ('names','masks','rows','paths','properties','faults'):
        for stream in ('cio','wire'):
            if case=='faults' and stream=='wire':
                continue
            key = case+'/'+stream+'.jsonl'
            a,b = lines(left/key),lines(right/key)
            if stream=='wire':
                a,b = normalize(a),normalize(b)
            table[key] = exact(key,a,b)
    table['write_test.price'] = exact('write_test.price',effects(left),effects(right))
    return table


def negative():
    record = dict(count=1,status=1,output='00')
    for k,v in [('count',0),('status',138),('output','ff')]:
        try:
            exact(k,[record],[dict(record,**{k:v})])
        except AssertionError:
            continue
        raise AssertionError(k)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('left',type=Path)
    p.add_argument('right',type=Path)
    p.add_argument('--check',type=Path)
    args = p.parse_args()
    negative()
    result = compare(args.left,args.right)
    if args.check:
        expected = json.loads(args.check.read_text())
        exact('accepted digests',[expected],[result])
    print(json.dumps(result,indent=2))
