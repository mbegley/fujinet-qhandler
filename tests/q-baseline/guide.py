import re, pathlib,console_test as t
text=(pathlib.Path(__file__).resolve().parents[2]/"docs/sql-manager.md").read_text()
t.cases=[]
for block in re.findall(r'```text\n(.*?)\n```',text,re.S):
    for cmd in block.splitlines():
        t.cases.append((cmd,'RETURN more' if cmd=='books.all' else '$ '))
        if cmd=='books.all': t.cases.append(('q','$ '))
t.cases.extend([('drop database scratch','Type YES'),('YES','OK')])
t.test()
