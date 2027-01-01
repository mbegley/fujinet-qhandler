import csv,io,re,random,subprocess
from pathlib import Path
random.seed(422)
expected=bytearray()
files=['utf-8','latin-1','cp1252']
for enc in files:
    alphabet='abcde0123 ,\n\r\t"àéÿ'+{'utf-8':'🌙名','latin-1':'\x80','cp1252':'€…'}[enc]
    buf=bytearray()
    line=1
    for i in range(5000):
        row=[''.join(random.choices(alphabet,k=random.randrange(36))) for _ in range(8)]
        out=io.StringIO(newline='')
        csv.writer(out).writerow(row)
        text=out.getvalue()
        expected.extend(f'{i+1} {line} {len(buf)}'.encode())
        for field in row:
            expected.extend(f' {len(field.encode())}:'.encode()+field.encode())
        expected.extend(b'\n')
        line+=len(re.findall(r'\r\n|[\r\n]',text))
        buf.extend(text.encode(enc))
    Path(enc).write_bytes(buf)
actual=subprocess.check_output(['./probe-check',*files])
assert actual==expected
print('15000 rows / 120000 fields, bytes + offsets + physical lines identical')
