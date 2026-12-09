import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HELPER_FLAG = "--sensor-helper"
HEARTBEAT = 0.5


def run_helper(sock_path):
    from multiprocessing import resource_tracker

    resource_tracker.register = lambda *args, **kwargs: None
    resource_tracker.unregister = lambda *args, **kwargs: None

    from macimu import IMU

    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    conn.connect(sock_path)

    imu = IMU(accel=True, gyro=False, lid=True)
    try:
        imu.start()
    except Exception as exc:
        conn.sendall(f"E {exc}\n".encode())
        conn.close()
        return 1

    conn.sendall(b"R\n")
    last_send = time.monotonic()
    try:
        while True:
            lines = []
            lid = imu.read_lid()
            if lid is not None:
                lines.append(f"L {lid:.2f}")
            for s in imu.read_accel():
                lines.append(f"A {s.x:.6f} {s.y:.6f} {s.z:.6f}")
            now = time.monotonic()
            if lines:
                conn.sendall(("\n".join(lines) + "\n").encode())
                last_send = now
            elif now - last_send > HEARTBEAT:
                conn.sendall(b"H\n")
                last_send = now
            time.sleep(0.01)
    except OSError:
        pass
    finally:
        imu.stop()
        conn.close()
    return 0


def _helper_args(sock_path):
    if getattr(sys, "frozen", False):
        return [sys.executable, HELPER_FLAG, sock_path]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [sys.executable, os.path.join(root, "main.py"), HELPER_FLAG, sock_path]


def _applescript_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class SensorLink:
    IDLE = "idle"
    AUTHORIZING = "authorizing"
    RUNNING = "running"
    DENIED = "denied"
    FAILED = "failed"
    STOPPED = "stopped"

    def __init__(self, prompt):
        self.prompt = prompt
        self.state = self.IDLE
        self.error = None
        self._dir = None
        self._server = None
        self._conn = None
        self._proc = None
        self._buffer = b""

    def start(self):
        self.stop()
        self._dir = tempfile.mkdtemp(prefix="gicirt-")
        sock_path = os.path.join(self._dir, "sensor.sock")
        self._server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._server.bind(sock_path)
        self._server.listen(1)
        self._server.setblocking(False)

        command = "exec " + " ".join(shlex.quote(a) for a in _helper_args(sock_path)) + " >/dev/null 2>&1"
        script = (
            f"do shell script {_applescript_string(command)} "
            f"with prompt {_applescript_string(self.prompt)} "
            "with administrator privileges"
        )
        self._proc = subprocess.Popen(
            ["osascript", "-e", script],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.error = None
        self.state = self.AUTHORIZING

    def poll(self):
        samples = []
        lid = None
        if self._server is None:
            return samples, lid

        if self._conn is None:
            try:
                self._conn, _ = self._server.accept()
                self._conn.setblocking(False)
            except BlockingIOError:
                if self._proc and self._proc.poll() is not None:
                    self._finish(self.DENIED)
                return samples, lid

        closed = False
        while True:
            try:
                chunk = self._conn.recv(65536)
            except BlockingIOError:
                break
            except OSError:
                closed = True
                break
            if not chunk:
                closed = True
                break
            self._buffer += chunk

        *lines, self._buffer = self._buffer.split(b"\n")
        for line in lines:
            kind = line[:1]
            if kind == b"A":
                _, x, y, z = line.split()
                samples.append((float(x), float(y), float(z)))
            elif kind == b"L":
                lid = float(line.split()[1])
            elif kind == b"R":
                self.state = self.RUNNING
            elif kind == b"E":
                self.error = line[2:].decode(errors="replace")
                self.state = self.FAILED

        if closed:
            self._finish(self.FAILED if self.state == self.FAILED else self.STOPPED)
        return samples, lid

    def _finish(self, state):
        self.stop()
        self.state = state

    def stop(self):
        for sock in (self._conn, self._server):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._conn = None
        self._server = None
        self._buffer = b""
        if self._dir:
            shutil.rmtree(self._dir, ignore_errors=True)
            self._dir = None
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
        self._proc = None
        self.state = self.IDLE
