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
    ("r=select title,author,case id when 1 then null when 2 then '' else notes end notes from books order by id", "100 records"),
    ("r.columns", "title, author, notes"),
    ("r.index[11]", "11"),
    ("r['title','author']", "Deception Point, Brown\\, Dan"),
    ("index=r.index", "11"),
    ("index++", "12"),
    ("author=r['author']", "Brown\\, Dan"),
    ("r.index[index]", "12"),
    ("author", "Brown\\, Dan"),
    ('field="title"', "title"),
    ("r[field]", "New Moon"),
    ("r.next", "13"),
    ("r.previous", "12"),
    ("r.index[101]", "Index out of range"),
    ("r.errors", "Index out of range"),
    ("r.index", "12"),
    ("s=select title from books where author=:author order by id", "6 records"),
    ("s.last", "6"),
    ("r.first", "1"),
    ("r['notes']", "NULL"),
    ("r.next", "2"),
    ("r['notes']", '""'),
    ("s.index", "6"),
    ("r=select bad from books", "no such column"),
    ("sql.errors", "no such column"),
    ("r.index", "2"),
    ("s=select title as x,id as x from books", "100 records"),
    ("s['x']", "Ambiguous"),
    ("s.drop", "OK"),
    ("s=with e as (select 1) select * from e where 0", "0 records"),
    ("s.first", "Empty result"),
    ("s.drop", "OK"),
    ("n=2147483647", "2147483647"),
    ("n++", "overflow"),
    ("r.index[4]", "4"),
    ("author=r['notes']", "too long"),
    ("author", "Brown\\, Dan"),
    ("select * from books order by id", "RETURN more"),
    ("q", "$ "),
    ("create table log(id integer primary key, note text)", "OK"),
    ("insert into log(note) values ('abc')", "1 row affected"),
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
    ("CREATE DATABASE work", "OK"),
    ("SHOW DATABASES", "demo, work"),
    ("use work", "OK"),
    ("sql.database", "work"),
    ("create table example(x)", "OK"),
    ("use demo", "OK"),
    ("drop database work", "Type YES"),
    ("no", "Cancelled"),
    ("drop database work", "Type YES"),
    ("YES", "OK"),
    ("show databases", "demo"),
]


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
    mem[sp+1] = 0x98
    mem[0xe456] = mem[0xe459] = 0x60
    output = ""
    low = 0x9800
    hw = 255
    commands = iter(cases)
    previous, expected = "start", "Books - disposable writes"
    retry = None
    for step in range(12000000):
        if cpu.pc == 0xe456:
            if mem[0x342] == 11:
                output += '\n' if cpu.a == 155 else chr(cpu.a)
            else:
                assert mem[0x342] == 5
                print(previous, '=>', output.strip(), flush=True)
                assert expected in output, (expected, output)
                output = ""
                case = next(commands, None)
                if not case:
                    print("Passed", len(cases), "commands. Peak software/hardware stack deltas",
                          0x9800-low, 255-hw)
                    return
                previous, expected = case
                addr = cpu.WordAt(0x344)
                data = previous.encode() + b'\x9b'
                mem[addr:addr+len(data)] = data
                mem[0x348] = len(data)
            cpu.y = 1
        elif cpu.pc == 0xe459:
            frame = bytes(mem[0x300:0x30c])
            dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack("<BBBBHHHH", frame)
            payload = bytes(mem[addr:addr+size]) if direction == 128 else None
            data = net.sio(dev,cmd,aux,size,payload)
            assert isinstance(data,bytes), (frame,payload,data)
            if retry:
                assert retry == (frame,payload)
                retry = None
            elif cmd == ord("Q") and (payload[10] in b"ND" or b"insert into" in payload):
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
