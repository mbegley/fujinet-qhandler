"""Run from the demo build directory beside dist. Requires py65 and demo.xex."""
from pathlib import Path
import os
import socket
import struct
import subprocess
import tempfile
import time
from py65.devices.mpu6502 import MPU

dist = Path("../dist").resolve()
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", 0))
sock.settimeout(5)
trace = None


def send(*values):
    if trace is not None:
        trace.append((time.monotonic_ns(), 'tx', values[0], len(values)))
    sock.sendto(bytes(values), peer)


def receive():
    global peer
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        packet, peer = sock.recvfrom(2048)
        code = packet[0]
        if trace is not None:
            trace.append((time.monotonic_ns(), 'rx', code, len(packet),
                          packet[3] if code == 0x81 and len(packet)>3 else
                          packet[1] if code == 2 and len(packet)==2 else None))
        if code in (0xc2, 0xc4):
            send(code + 1)
        elif code == 0xc6:
            send(0xc7, 100)
        elif code in (0xc1, 0x81, 2):
            return packet
    raise TimeoutError("No NetSIO response")


def checked(data):
    total = sum(data)
    while total > 255:
        total = (total & 255) + (total >> 8)
    return bytes(data) + bytes([total])


def sio(device, cmd, aux, length, payload=None, fault=None):
    if trace is not None:
        trace.append((time.monotonic_ns(), 'command', device, cmd, aux, length))
    send(0xc7, 100)
    send(0x11)
    send(2, *checked(struct.pack("<BBH", device, cmd, aux)), 0)
    send(0x18, 1)
    ack = receive()
    assert ack[:2] == b"\x81\x01", ack
    if ack[2] == 0:
        return None
    if ack[3] == ord("N"):
        return False
    assert ack[3] == ord("A"), ack
    if payload is not None:
        assert int.from_bytes(ack[4:], "little") == length + 1, ack
        frame = bytearray(checked(payload))
        if fault == "checksum":
            frame[-1] ^= 1
        if fault in ("short", "missing"):
            send(2, *frame[:2 if fault == "short" else -1], 0)
            assert receive() == b"\x02E"
            return False
        send(2, *frame[:-1], 0)
        send(9, frame[-1], 2)
        ack = receive()
        if fault == "checksum":
            assert ack[3] == ord("E"), ack
            return False
        assert ack[3] == ord("A"), ack
    done = receive()
    if done == b"\x02E" and fault == "reject":
        return False
    assert done == b"\x02C", done
    if length and payload is None:
        data = bytearray()
        while len(data) <= length:
            data.extend(receive()[1:])
        assert len(data) == length + 1 and checked(data[:-1]) == data
        return bytes(data[:-1])
    return b""


def run_xex():
    cpu = MPU()
    mem = cpu.memory
    image = Path("demo.xex").read_bytes()
    assert image[:2] == b"\xff\xff"
    pos = 2
    while pos < len(image):
        start, end = struct.unpack_from("<HH", image, pos)
        pos += 4
        mem[start:end+1] = image[pos:pos+end-start+1]
        pos += end-start+1
    cpu.pc = cpu.WordAt(0x2e0)
    mem[0x58:0x5a] = [0, 0x80]
    mem[0xe459] = 0x60  # RTS after emulating the OS call
    reads = []
    for step in range(500000):
        if step % 500 == 0:
            mem[0x14] = (mem[0x14] + 1) & 255
        if cpu.pc == 0xe459:
            dcb = bytes(mem[0x300:0x30c])
            dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack("<BBBBHHHH", dcb)
            assert dev == 0x79 and unit == 1
            data = bytes(mem[addr:addr+size]) if direction == 128 else None
            reply = sio(dev, cmd, aux, size, data)
            assert isinstance(reply, bytes), dcb
            mem[0x303] = 1
            if cmd == ord("R"):
                reads.append(dcb)
                if len(reads) == 1:
                    mem[0x303] = 138  # lose first reply after device advances
                    reply = b""
            mem[addr:addr+len(reply)] = reply
        before = cpu.pc
        cpu.step()
        if cpu.pc == before:
            break
    output = "".join(chr(c+32 if c < 64 else c) for c in mem[0x8000:0x8012])
    assert output == "Hello from FujiNet", output
    assert len(reads) == 2 and reads[0] == reads[1]
    print(output, "(lost READ replay passed)")


def network():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        server.settimeout(3)
        spec = f"N:TCP://127.0.0.1:{server.getsockname()[1]}/".encode().ljust(256, b"\0")
        assert sio(0x71, ord("O"), 12, 256, spec) == b""
        conn, _ = server.accept()
        with conn:
            conn.sendall(b"fuji")
            for _ in range(20):
                if int.from_bytes(sio(0x71, ord("S"), 0, 4)[:2], "little") == 4:
                    break
                time.sleep(.01)
            assert sio(0x71, ord("R"), 4, 4) == b"fuji"
            assert sio(0x71, ord("C"), 0, 0) == b""


def test(enabled):
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp)/"fnconfig.ini"
        config.write_text(f"[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport={sock.getsockname()[1]}\n")
        env = os.environ.copy()
        env.pop("FUJINET_DEMO_DB", None)
        if enabled:
            env["FUJINET_DEMO_DB"] = str(Path("demo.db").resolve())
        with open("loopback.log", "w") as log:
            proc = subprocess.Popen(["./fujinet", "-c", str(config), "-s", tmp],
                                    cwd=dist, env=env, stdout=log, stderr=log)
            try:
                assert receive()[0] == 0xc1
                send(0xc7, 100)
                time.sleep(.15)
                boot = sio(0x31, ord("R"), 1, 128)
                assert boot and any(boot)
                assert sio(0x71, 0xff, ord("R"), 1) == b"@"
                network()
                print("D1 boot sector and N1 TCP read OK, database enabled =", enabled)
                if enabled:
                    for fault in ("checksum", "short", "missing"):
                        assert sio(0x79, ord("O"), 4, 4, b"demo", fault) is False
                        assert sio(0x79, ord("S"), 0, 16)[1] == 0
                    run_xex()
                else:
                    assert sio(0x79, ord("S"), 0, 16) is None
            finally:
                proc.terminate()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    test(False)
    test(True)
