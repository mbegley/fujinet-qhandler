import re,statistics,math
from pathlib import Path
def summary(a):
    if not a:return 'none'
    return '/'.join(str(round(x,1)) for x in [statistics.median(a),sorted(a)[math.ceil(.95*len(a))-1],max(a)])
for p in sorted(Path('native').glob('*.log')):
    s=p.read_text(errors='replace')
    a=list(map(int,re.findall(r'^us . (\d+)',s,re.M)))
    if a:print(p,len(a),summary(a),s.count('refused -'),re.findall('post-stop .*',s))
s=Path('native/timing.log').read_text(errors='replace')
for mode in ['inspect','preview','apply']:
    a=[tuple(map(int,x)) for x in re.findall('job '+mode+r' (\d+) (\d+) (\d+)',s)]
    release=list(map(int,re.findall(r'release (\d{14,})',s)))
    print(mode,len(a),summary([(y-x)/1e3 for x,y,z in a]),summary([(z-y)/1e3 for x,y,z in a]),summary([(r-y)/1e3 for x,y,z in a for r in release if y<=r<=z]))
