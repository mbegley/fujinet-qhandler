"""Execute the native client against the real PC binary, bridging only OS calls."""
from pathlib import Path
import os
import sqlite3
import struct
import subprocess
import tempfile
import time
import resource

import loopback as net
from py65.devices.mpu6502 import MPU

cases = [
    ("r=select title,last_name||', '||first_name as author,"
     "case b.id when 1 then null when 2 then '' else notes end notes "
     "from books b join authors a on b.author=a.id order by b.id", "100 records"),
    ("r.columns", "title, author, notes"),
    ("r.index[11]", "Deception Point"),
    ("r['title','author']", "Deception Point, Brown\\, Dan"),
    ("index=r.index", "11"),
    ("index++", "12"),
    ("author=r['author']", "Brown\\, Dan"),
    ("r.index[index]", "New Moon"),
    ("author", "Brown\\, Dan"),
    ('field="title"', "title"),
    ("r[field]", "New Moon"),
    ("r.next", "Lovely Bones"),
    ("r.previous", "New Moon"),
    ("r.index[101]", "Index out of range"),
    ("r.errors", "Index out of range"),
    ("r.index", "12"),
    ("s=select title from books b join authors a on b.author=a.id where last_name||', '||first_name=:author order by b.id", "6 records"),
    ("s.last", "Lost Symbol"),
    ("r.first", "Da Vinci Code"),
    ("r['notes']", "NULL"),
    ("r.next", "Harry Potter"),
    ("r['notes']", '""'),
    ("s.index", "6"),
    ("r=select bad from books", "no such column"),
    ("sql.errors", "no such column"),
    ("r.index", "2"),
    ("s=select title as x,id as x from books", "100 records"),
    ("s['x']", "Ambiguous"),
    ("s.drop", "OK"),
    ("s=with e as (select 1) select * from e where 0", "0 records"),
    ("s.all", "1 (0 rows)"),
    ("s.first", "Empty result"),
    ("s.drop", "OK"),
    ("n=2147483647", "2147483647"),
    ("n++", "overflow"),
    ("r.index[4]", "Angels and Demons"),
    ("author=r['notes']", "too long"),
    ("author", "Brown\\, Dan"),
    ("select * from books order by id", "RETURN more"),
    ("q", "$ "),
    ("create table log(id integer primary key, note text)", "OK"),
    ("insert into log(note) values ('abc')", "1 row affected"),
    ("\x1c\x1b", "$ "),
    ("sql.last_insert_id", "1"),
    ("select count(*) as total from log", "total\n1"),
    ("begin", "OK"),
    ("update books set title='changed' where id=1;", "1 row affected"),
    ("sql.rows_affected", "1"),
    ("rollback", "OK"),
    ("drop table log", "OK"),
    ("sql.rows_affected", "NULL"),
    ("variables", "author = Brown\\, Dan"),
    ("r.drop", "OK"),
    ("select 9223372036854775807 as big", "9223372036854775807"),
    ("select x'1234' as raw", "<BLOB 2>"),
    ("select 2.5 as realvalue", "2.5"),
    ("select 'a,b' as textvalue", r"a\,b"),
    ("v=select 9223372036854775807 as big", "1 records"),
    ("n=v['big']", "Integer overflow"),
    ("n", "2147483647"),
    ("v.drop", "OK"),
    ("update books set title='a' where id=999", "0 rows affected"),
    ("sql.last_insert_id", "NULL"),
    ("select 1; delete from books", "one statement"),
    ("select count(*) as total from books", "total\n100"),
    ("select ISBN,publisher,price from books where id=1", "9780552149518"),
    ("select sum(available) as stock from books", "stock\n95"),
    ("show tables", "books"),
    ("describe books", "title"),
    ("describe authors", "first_name"),
    ("select count(*) as total from authors", "total\n60"),
    ("select count(*) as total from books b join authors a on b.author=a.id", "total\n100"),
    ("update books set author=999 where id=1", "FOREIGN KEY constraint failed"),
    ("delete from authors where id=1", "FOREIGN KEY constraint failed"),
    ("CREATE DATABASE work", "OK"),
    ("SHOW DATABASES", "demo, work"),
    ("use work", "OK"),
    ("sql.database", "work"),
    ("create table example(x)", "OK"),
    ("held=select 99 as id", "1 records"),
    ("saved=held.first", "Record 1"),
    ("held.drop", "OK"),
    ("use demo", "OK"),
    ("drop database work", "Type YES"),
    ("YES", "Drop dependent"),
    ("saved.drop", "OK"),
    ("drop database work", "Type YES"),
    ("no", "Cancelled"),
    ("drop database work", "Type YES"),
    ("YES", "OK"),
    ("show databases", "demo"),
]


cases += [
    ("reconnect", "disposable writes"),
    ("r=select id,title from books order by id","100 records"),
    ("a=r.first","Record 1"), ("b=r.next","Record 2"),
    ("r.next['id','id']", "3, 3"), ("r.current['title']", "Harry Potter"),
    ("a['id']", "1"), ("r.index","3"),
    ("r.index[4]['title','id']", "Angels and Demons, 4"),
    ("a.index","1"), ("a.columns","id, title"), ("a.next","Fixed record"),
    ("x=a['title']", "Da Vinci"), ("a=r.last['title','id']", "Select one"),
    ("r.index","4"), ("b=r.previous", "Record 3"),
    ("r=select 45 as id","1 records"), ("a","1, Da Vinci"), ("b['id']","3"),
    ("r=r.first","Record 1"), ("r['id']","45"),
    ("b.drop","OK"), ("a.drop","OK"), ("x","Da Vinci"), ("r.drop","OK"),
    ("p=select 1 as id","1 records"), ("a=p.current","Record 1"),
    ("p.drop","OK"), ("a['id']","1"),
    ("p=select 2 as id where 0","0 records"), ("a=p.first","Empty result"),
    ("a['id']","1"), ("p.drop","OK"),
    *[(f"p{i}=select {i} as id","1 records") for i in range(7)],
    ("p=select 8 as id","Too many results"),
    ("a.drop","OK"), ("p=select 8 as id","1 records"),
    ("b=p.first","Record 1"), ("p=select 9 as id","Too many results"),
    ("p['id']","8"), ("b['id']","8"),
    ("reconnect","disposable writes"), ("b.index","Unknown result"),
    ("r=with recursive n(i) as (values(1) union all select i+1 from n where i<180) select i from n", "180 records"),
    ("v=r.last", "Record 180"), ("r.first","1"), ("v['i']","180"), ("r.index","1"),
    ("select 42","42"), ("\x1c\x7e3","43"), ("\x1c\x1c","42"),
    ("select 5\x1c\x1d6","56"),
    ("select 13\x1e2","123"), ("\x1c\x01\x05\x1e\xfe","12"),
    ("bad\x15select 7","7"), ("bad\x1b","$ "),
    ("select 1"+" "*376,"1"), ("select 1"+" "*377,"Input too long"),
    ("select 8 as n /*"+"a"*300+"*/","8"),
    ("t='"+'t'*96+"'",'tttt'),
    ("u=t","tttt"), ("select :t,:u /*"+"a"*360+"*/","Request exceeds"),
    ("", "$ "), ("history","RETURN more"), ("q","$ "),
]


cases += [
    ("reconnect", "disposable writes"),
    ("books=select title,price,notes from books order by id", "100 records"),
    ("b=books.first", "Record 1"),
    ("books[:title]= 'O''Brien, first'", "Edited 1"),
    ("b[:title]", r"O'Brien\, first"),
    ("select title from books where id=1","Da Vinci"),
    ('books.next["title", :price] = "New \\"Title\\"", 1.23', "Edited 2"),
    ("books.current[:price,:title]", r'1.23, New \"Title\"'),
    ("books.next[:price,:title] = 4", "Missing value"),
    ("books.index", "2"),
    ("books.previous[:price,:notes]=2.35,NULL", "Edited 1"),
    ("books[:title,:price,:notes]", r"O'Brien\, first, 2.35, NULL"),
    ("books.save","Saved 1"),
    ("books.save","Saved 0"),
    ("select price from books where id=2","6.99"),
    ("select price from books where id=1","2.35"),
    ("books.save_all","Saved 1"), ("books.save_all","Saved 0"),
    ("select price from books where id=2","1.23"),
    ("books.index[3][:title]='it\\'s nice'", "Edited 3"),
    ("books[:title]", "it's nice"),
    ("b[:price]=4.5", "Edited 1"), ("books.index","3"),
    ("b.save", "Saved 1"), ("books.index","3"),
    ("books[:title,:price]='a',bad", "Invalid edit value"),
    ("books[:title]", "it's nice"),
    ("books[:price,:price]=2,3", "repeated field"),
    ("books[:price]=3.3.3", "Invalid"),
    ("books.first[:price]=99", "Edited 1"),
    ("books.next[:available]=1", "Unknown column"),
    ("books.index","1"),
    ("books.index[3][:title]=null","Edited 3"),
    ("books.save_all", "NOT NULL"),
    ("select price from books where id=1","4.5"),
    ("books[:price]","99"),
    ("books.index[3][:title]='third'", "Edited 3"),
    ("books.save_all","Saved 2"),
    ("books.drop","OK"),
    ("b[:title]='kept'", "Edited 1"), ("b.save","Saved 1"),
    ("select title from books where id=1", "kept"),
    ("b.drop","OK"),
    ("r=select * from books order by id desc", "100 records"),
    ("r[:id]=1", "Primary key"),
    ("r[:title]='changed'", "Edited 1"),
    ("update books set title='different' where id=100", "1 row affected"),
    ("r.save","Row changed"), ("r[:title]", "changed"),
    ("r=select count(*) as n from books","1 records"),
    ("r[:n]=20","Edited 1"), ("r.save","Need simple table"),
    ("r.drop","OK"),
]


cases += [
    ("r=select id as n from books order by id limit 20", "20 records"),
    ("r.index[5]", "5"),
    ("r.all", "n\n1\n2\n3"),
    ("", "18\n19\n20"),
    ("r.index", "5"),
    ("r.next", "6"),
    ("r.all", "RETURN more"),
    ("q", "$ "),
    ("r.index", "6"),
    ("r.next", "7"),
    ("r=select title from books order by id limit 2", "2 records"),
    ("r[:title]='pending'", "Edited 1"),
    ("r.all", "title\npending\n"),
    ("r.drop", "OK"),
]


cases += [
    ("reconnect", "disposable writes"),
    ("books=select b.price,a.last_name,b.author from books b join authors a on b.author=a.id "
     "where a.id=1 order by b.id", "6 records"),
    ("b=books.first", "Record 1"),
    ("books[:price,:last_name]=14.25,'Baker'", "Edited 1"),
    ("books.save", "Saved 1"),
    ("books.next[:last_name]", "Baker"),
    ("select price from books where id=1", "14.25"),
    ("select last_name from authors where id=1", "Baker"),
    ("books[:price]=17.5", "Edited 2"),
    ("b[:last_name]='Black'", "Edited 1"),
    ("b.save", "Saved 1"),
    ("books.current[:price,:last_name]", "17.5, Black"),
    ("books.save_all", "Saved 1"),
    ("books.save_all", "Saved 0"),
    ("b[:last_name]='Red'", "Edited 1"),
    ("books[:last_name]='Blue'", "Edited 2"),
    ("books.save_all", "Conflicting edits"),
    ("b.save", "Conflicting edits"),
    ("select last_name from authors where id=1", "Black"),
    ("books[:last_name]='Red'", "Edited 2"),
    ("books.save_all", "Saved 2"),
    ("books.last[:last_name]", "Red"),
    ("books[:author]=2", "Join column is fixed"),
    ("books[:price,:last_name]=46.25,null", "Edited 6"),
    ("books.save", "NOT NULL"),
    ("select count(*) as n from books where price=46.25", "n\n0"),
    ("books[:price]", "46.25"),
    ("books[:last_name]='Brown'", "Edited 6"),
    ("books.save", "Saved 1"),
    ("b[:last_name]", "Brown"),
    ("b.drop", "OK"),
    ("books=select books.*,authors.* from books join authors on author=authors.id "
     "order by books.id", "100 records"),
    ("books[:price]=13.45", "Edited 1"),
    ("books.save", "Saved 1"),
    ("select price from books where id=1", "13.45"),
    ("books.drop", "OK"),
]


def editor_checks(cpu, labels):
    """Call the native cc65 fastcall routines without an SIO or editor script."""
    mem = cpu.memory
    buf = 0xaf00

    def call(name, arg, keys=b""):
        cpu.pc = labels["._"+name]
        cpu.a, cpu.x = arg & 255, arg >> 8
        cpu.stPushWord(0x5ff)
        stream = iter(keys)
        for _ in range(1000000):
            if cpu.pc == 0x600:
                return cpu.a + 256*cpu.x
            if cpu.pc == 0xe456:
                if mem[0x342+cpu.x] == 7:
                    cpu.a = next(stream)
                cpu.y = 1
            cpu.step()
        raise AssertionError(name)

    expected = []
    for n in [b"", b"a", b"a"] + [str(i).encode() for i in range(34)] + [
            bytes([65+i])*384 for i in range(12)]:
        mem[buf:buf+len(n)+1] = n+b"\0"
        call("remember", buf)
        if n and (not expected or n != expected[-1]):
            expected.append(n)
        while len(expected)>32 or sum(len(e)+1 for e in expected)>4096:
            expected.pop(0)
        assert mem[labels["._history_count"]] == len(expected)
        for i, entry in enumerate(expected):
            addr = call("history_at", i)
            assert bytes(mem[addr:addr+len(entry)+1]) == entry+b"\0"

    for keys, result in [(b"bc\x01a\x05d", b"abcd"), (b"abc\x01\xfe", b"bc"),
                         (b"abc\x01\x1f\xfe", b"ac"), (b"a\x1eb\x1fc", b"bac"),
                         (b"draft\x1e\x1c\x1dX", b"drafXt"),
                         (b"a"*75+b"\x15b", b"b")]:
        call("edit", buf, keys+b"\x9b")
        assert bytes(mem[buf:buf+len(result)+1]) == result+b"\0"
    print("Native editor and history checks passed")


def exercise():
    cpu = MPU()
    mem = cpu.memory
    image = Path("console.xex").read_bytes()
    pos = 0
    while pos < len(image):
        if image[pos:pos+2] == b'\xff\xff':
            pos += 2
        start, end = struct.unpack_from("<HH", image, pos)
        pos += 4
        mem[start:end+1] = image[pos:pos+end-start+1]
        pos += end-start+1
    labels = {name: int(addr, 16) for _, addr, name in
              (line.split() for line in Path("console.lbl").read_text().splitlines())}
    cpu.pc = labels["._main"]
    sp = labels[".sp"]
    mem[sp+1] = 0xb4
    mem[0xe456] = mem[0xe459] = 0x60
    sandbox = MPU(memory=mem.copy())
    sandbox.memory[89] = 0xbc
    editor_checks(sandbox, labels)
    output = ""
    low = 0xb400
    hw = 255
    commands = iter(cases)
    keys = []
    mem[89]=0xbc
    mem[95]=0xbc
    high_count=0
    previous, expected = "start", "Books - disposable writes"
    retry = None
    for step in range(45000000):
        if cpu.pc == 0xe456:
            cmd = mem[0x342+cpu.x]
            if cmd == 11:
                assert mem[709:711] == [12,32] and mem[712] == 0, mem[709:713]
                output += '\n' if cpu.a == 155 else chr(cpu.a)
                if cpu.a == 155:
                    mem[84] = min(23, mem[84]+1)
            elif cmd in (5,7):
                if not keys:
                    high_count=max(high_count,mem[labels["._history_count"]])
                    assert high_count<=32
                    if cmd == 7:
                        output += "$ "
                    print(previous, '=>', output.strip(), flush=True)
                    assert expected in output, (expected, output)
                    output = ""
                    case = next(commands, None)
                    if not case:
                        assert high_count==32
                        print("Passed", len(cases), "commands. Peak software/hardware stack deltas",
                              0xb400-low, 255-hw)
                        return
                    previous, expected = case
                    keys = list(previous.encode())
                    if not previous.endswith('\x1b'):
                        keys.append(155)
                if cmd == 7:
                    cpu.a = keys.pop(0)
                else:
                    addr = cpu.WordAt(0x344)
                    mem[addr:addr+len(keys)] = keys
                    mem[0x348] = len(keys)
                    keys = []
            else:
                assert cmd == 3
            cpu.y = 1
        elif cpu.pc == 0xe459:
            frame = bytes(mem[0x300:0x30c])
            dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack("<BBBBHHHH", frame)
            payload = bytes(mem[addr:addr+size]) if direction == 128 else None
            # Allow the PC bus to finish the previous command before COMMAND falls again.
            time.sleep(.002)
            try:
                data = net.sio(dev,cmd,aux,size,payload)
            except TimeoutError:
                print("NetSIO timeout, returning SIO status 138", flush=True)
                mem[0x303] = 138
                cpu.step()
                continue
            assert isinstance(data,bytes), (frame,payload,data)
            if retry:
                assert retry == (frame,payload)
                retry = None
            elif cmd == ord("Q") and (payload[10] in b"NDGWV" or b"insert into" in payload):
                retry = (frame,payload)
                mem[0x303] = 138
                cpu.step()
                continue
            mem[addr:addr+len(data)] = data
            mem[0x303] = 1
        cpu.step()
        if cpu.sp < hw:
            hw = cpu.sp
        if mem[sp+1] >= 0x90 and mem[sp+1] * 256 + mem[sp] < low:
            low = cpu.WordAt(sp)
    raise AssertionError((previous,output,cpu.pc))


def test():
    with tempfile.TemporaryDirectory() as root:
        db = Path(root)/"books-demo.db"
        with sqlite3.connect(db) as conn:
            conn.executescript(Path(__file__).with_name('books.sql').read_text().replace(".bail on",""))
        conn.close()
        config = Path(root)/"test.ini"
        config.write_text(f"[BOIP]\nenabled=1\nhost=127.0.0.1\nport={net.sock.getsockname()[1]}\n")
        env = dict(os.environ, FUJINET_CONSOLE_DB=str(db), FUJINET_CONSOLE_ROOT=root, FUJINET_CONSOLE_WRITES="disposable")
        fixture = Path(root)/"demo.db"
        with sqlite3.connect(fixture) as conn:
            conn.executescript(Path(__file__).with_name('demo.sql').read_text())
        conn.close()
        env["FUJINET_DEMO_DB"] = str(fixture)
        sd = Path(root)/"SD"
        sd.mkdir()
        with open("console-test.log", "w") as log:
            proc = subprocess.Popen(["./fujinet", "-c", str(config), "-s", str(sd)], cwd=net.dist,
                                    env=env, stdout=log, stderr=log)
            try:
                assert net.receive()[0] == 0xc1
                net.send(0xc7,100)
                time.sleep(.1)
                net.run_xex()
                exercise()
                net.run_xex()
            finally:
                proc.terminate()
                proc.wait(5)
                print("Firmware peak RSS (Linux KiB):", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == "__main__":
    test()
