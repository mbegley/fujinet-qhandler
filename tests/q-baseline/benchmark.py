"""Read a ca65 resident listing and one or more core tier directories."""
from pathlib import Path
import sys
import re
import json
from collections import defaultdict

labels = []
for line in Path(sys.argv[1]).read_text().splitlines():
    match = re.match(r'^([0-9A-F]{6})r 1 .{14}([A-Za-z_]\w*):',line)
    if match:
        labels.append((int(match[1],16),match[2]))
assert labels[0][1]=='vectors' and labels[-1][1]=='endcode'
for (start,name),(end,_) in zip(labels,labels[1:]):
    print(f'{start:04x} {name} {end-start}')
print('path step cycle stack calls bytes SIOV-ms')
names = ('open staged staged staged staged staged staged staged submit cold hot meta '
         'scalar resume nav input config async wait status result close').split()
samples = defaultdict(list)
for arg in sys.argv[2:]:
    events = (Path(arg)/'paths/metrics.jsonl').read_text().splitlines()
    for line,key in zip(events,names*3,strict=True):
        case,cmd,steps,cycles,stack,calls = json.loads(line)
        samples[key].append((steps,cycles,stack,len(calls),sum(c[1] for c in calls),
                             round(sum(c[2] for c in calls)/1e6,2)))
for key,rows in samples.items():
    print(key,len(rows),*(f'{min(col)}..{max(col)}' for col in zip(*rows)))
