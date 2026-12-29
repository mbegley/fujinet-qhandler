"""Private sizing only. Never install the resulting images or connect to SIO."""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
src = root/'qhandler'
out = Path(sys.argv[1]).resolve()
out.mkdir()
if not __debug__:
    raise SystemExit("assertions required")
original = (src/'resident.s').read_text()


def build(name, text):
    folder = out/name
    folder.mkdir()
    for file in ('build.py', 'loader.s'):
        shutil.copy(src/file, folder)
    (folder/'resident.s').write_text(text)
    subprocess.run([sys.executable, 'build.py', 'link'], cwd=folder, check=True)
    link = folder/'link'
    binary = (link/'resident.bin').read_bytes()
    labels = {}
    listing = (link/'resident.lst').read_text()
    for line in listing.splitlines():
        match = re.match(r'^([0-9A-F]{6})r 1 .{14}([A-Za-z_]\w*):', line)
        if match:
            labels[match[2]] = int(match[1], 16)
    assert labels['endcode'] == len(binary) == labels['storage']+913
    print(name, 'code', labels['storage'], 'resident sha256', hashlib.sha256(binary).hexdigest(), flush=True)
    if name == 'base':
        assert (link/'QHANDLER.XEX').read_bytes() == (src/'QHANDLER.XEX').read_bytes()
    return listing, labels


def exits(text, listing):
    # Redirect nearby long branches to one existing absolute jump per group.
    rows = text.splitlines()
    jumps = {}
    line = 0
    for row in listing.splitlines():
        m = re.fullmatch(r'([0-9A-F]{6})r 1  (?:.. 03 4C rr|4C rr rr  )   ( +j(\w\w) (\w+))', row)
        if not m:
            continue
        line = rows.index(row[24:], line)
        jumps.setdefault(m[4], []).append((int(m[1],16), line, m[3]))
        line += 1
    inverse = dict(eq='ne', ne='eq', mi='pl', pl='mi', cs='cc', cc='cs')
    groups = changes = 0
    for dest, items in jumps.items():
        while items:
            def score(anchor):
                return sum(other != anchor and other[2] != 'mp' and
                           abs(other[0]-anchor[0]) <= 120 for other in items)
            anchor = max(items, key=score)
            if not score(anchor):
                break
            pos, i, op = anchor
            items.remove(anchor)
            label = f'far{groups}'
            groups += 1
            jump = label+': jmp '+dest
            # Named fall-through preserves all existing anonymous labels.
            rows[i] = jump if op == 'mp' else f'    b{inverse[op]} {label}end\n{jump}\n{label}end:'
            for p, j, kind in items.copy():
                if abs(p-pos) <= 120 and kind != 'mp':
                    rows[j] = f'    b{kind} {label}'
                    changes += 1
                    items.remove((p,j,kind))
    print('shared exits', groups, 'redirected', changes, flush=True)
    assert changes
    return '\n'.join(rows)+'\n'


def outline(text):
    """Extract exact straight-line repeats. Exclude stack, calls, branches and labels."""
    rows = text.splitlines()
    count = 0
    routines = []
    while True:
        occurrences = {}
        for i in range(len(rows)):
            size = 0
            block = []
            for row in rows[i:i+20]:
                inst = row.split(';')[0].strip()
                if not re.fullmatch(r'(lda|ldx|ldy|sta|stx|sty|ora|and|eor|cmp|cpx|cpy|adc|sbc|inc|dec) [#$\w+]+(,[xy])?|clc|sec|asl|lsr|inx|dex|iny|dey|tax|tay|tya|txa', inst):
                    break
                block.append(inst)
                size += 1 if ' ' not in inst else 2 if re.search(r' (#|\$..$)', inst) else 3
                if size >= 5:
                    starts = occurrences.setdefault((size, tuple(block)), [])
                    if not starts or starts[-1]+len(block) <= i:
                        starts.append(i)
        gain, code, starts = max(((n-3)*len(loc)-n-1, block, loc)
                                 for (n,block),loc in occurrences.items())
        if gain <= 0:
            break
        name = f'common{count}'
        count += 1
        routines.append(name+':\n    '+'\n    '.join(code)+'\n    rts')
        for i in reversed(starts):
            rows[i:i+len(code)] = ['    jsr '+name]
    print('leaf helpers',count,flush=True)
    rows[rows.index('storage:'):rows.index('storage:')] = routines
    return '\n'.join(rows)+'\n'


def compact(text):
    def swap(start, stop, new):
        nonlocal text
        i = text.index(start)
        j = text.index(stop, i+len(start))
        text = text[:i]+new+text[j:]

    swap('rawStart:\n', '    jsr setStream', '''rawIndex:
    lda active
    clc
    adc #127
    tax
    rts
rawStart:
    jsr rawIndex
    jsr saveWindow
''')
    swap('    ldx active\n    lda rawPark+9,x', '    jmp ok', '''    jsr rawIndex
    jsr loadWindow
''')
    swap('    lda streamop\n    sta parked+10,x', 'selectedrow:', '''    jsr saveWindow
''')
    text = text.replace('    lda parked+10,x\n    sta streamop', '''loadWindow:
    lda parked+10,x
    sta streamop''')
    text = text.replace('unit:\n    ldy #130', '''saveWindow:
    lda streamop
    sta parked+10,x
    ldy #0
:   lda flags,y
    sta parked+1,x
    inx
    iny
    cpy #9
    bcc :-
    rts
unit:
    ldy #130''')
    swap('standardStatus:\n', '    jsr common8', '''standardStatus:
    jsr pendingInput
    tax
    lda flags
    cpx #0
    bne :+
''')
    swap('    pha\n    ldx #19\n:   lda identity,x', '    lda staged', '''    pha
    jsr restoreIdentity
    jsr clearTail
''')
    swap('sendK:\n', '    ldx #32', '''clearTail:
    lda #0
    ldx #11
:   sta frame+20,x
    dex
    bpl :-
    rts
sendK:
    tay
    jsr clearTail
    sty frame+30
''')
    # poll already bounds a terminal error to 1..20. Preserve FIELD split.
    swap('    lda #1\n:   cmp #14', 'poll:', '''    lda #1
:   tax
    ldy errors-1,x
    rts
errors:
    .byte 144,144,170,144,144,144,144,144,144,135
    .byte 171,146,144,162,144,144,144,144,144,144
''')
    return text


def framing(text, packed=True):
    # Synthetic Y only. Keep 32-byte prefix and full-width sequence evidence.
    i = text.index('    ldx #15', text.index('\nfetch:'))
    j = text.index('    clc', i)
    text = text[:i]+'''    ldx #15
:   lda frame,x
    cmp identity,x
    bne lost
    dex
    cpx #3
    bne :+
    dex
:   txa
    bpl :--
    lda frame+3
    cmp streamop
    bne lost
    ldx #1
:   lda frame+16,x
    cmp stream,x
    bne lost
    lda frame+20,x
    cmp offset,x
    bne lost
    dex
    bpl :-
    lda frame+18
    ora frame+19
    ldx #5
:   ora frame+26,x
    dex
    bpl :-
    cmp #0
    bne lost
'''+text[j:]
    if not packed:
        i = text.index('    ldx #5', text.index('\nfetch:'))
        j = text.index('    bne lost', i)
        return text[:i]+'''    ora frame+22
    ora frame+23
    ora frame+26
    ora frame+27
    ora frame+29
    ora frame+31
'''+text[j:]
    i = text.index('\nfetch:')
    j = text.index('\nfinishfetch:',i)
    part = re.sub(r'frame\+(28|25|24|30)\b', lambda m: 'frame+'+{'28':'24','25':'23','24':'22','30':'25'}[m[1]], text[i:j])
    return text[:i]+part+text[j:]


base, labels = build('base', original)
cuts = 'vectors open close special dispatch writeCommand rawStart tell chunk pendingInput bind note navigate inspect descriptor selection park put binary submit execute publish get restoreIdentity status select acceptHeader request poll fetch readreply finishRequest storage parked rawPark active contexts dbname identity reply frame endcode'.split()
for a,b in zip(cuts,cuts[1:]):
    print(f'{labels[a]:04x} {a} {labels[b]-labels[a]}')
shared = exits(original, base)
build('A',shared)
build('C',framing(original))
factored = outline(shared)
build('leaf', factored)
small = compact(factored)
build('local', small)
build('same',framing(small, False))
build('D',framing(small))

# Spend eight of the ten spare bytes on the most frequent delivery comparisons.
fast = framing(small, False)
for number in (6, 8, 10):
    helper = f'common{number}'
    start = fast.index(helper+':\n')
    end = fast.index('    rts\n', start)
    body = fast[start+len(helper)+2:end]
    fast = fast[:start]+fast[end+8:]
    fast = fast.replace('    jsr '+helper+'\n', body)
build('fast', fast)
