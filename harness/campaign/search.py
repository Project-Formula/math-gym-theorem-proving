"""One fresh, disconnected process per experiment. Never interpret submissions on the host."""

import os
import re
import selectors
import subprocess
import time
import uuid

from harness.lean_tasks.public_tools import tool

SEARCH = tool(
    "run_python",
    "Explore finite cases with Python 3 standard library. Print results. Fresh offline sandbox, "
    "no files retained. Experiments alone are not proofs.",
    {"code": {"type": "string", "minLength": 1, "maxLength": 24000}},
)

# Only these fixed bytes appear on the command line. Source arrives over stdin after readiness.
BOOT = """import os
print('SEARCH_READY', flush=True)
os.execl('/usr/bin/python3', 'python3', '-I', '-S', '-B', '-u', '-')
"""


def command(image, name):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("Search needs the frozen public image digest")
    return [
        "docker",
        "run",
        "-i",
        "--rm",
        "--pull=never",
        "--platform=linux/amd64",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--cpus=1",
        "--memory=1g",
        "--memory-swap=1g",
        "--pids-limit=24",
        "--ulimit=nofile=64:64",
        "--ulimit=core=0:0",
        "--ulimit=fsize=16777216:16777216",
        "--log-driver=none",
        "--no-healthcheck",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777",
        # Hide baked-in tasks, runner, protocol and any other public overlay.
        "--tmpfs=/opt/math-gym:rw,noexec,nosuid,nodev,size=1m,mode=0000",
        "--workdir=/tmp",
        "--entrypoint=/usr/bin/timeout",
        image,
        "--signal=KILL",
        "90",
        "/usr/bin/python3",
        "-I",
        "-S",
        "-B",
        "-u",
        "-c",
        BOOT,
    ]


class SearchSession:
    """Single use. Bound both directions even if the child never reads or prints forever."""

    def __init__(self, image, sequence):
        self.name = "math-search-" + uuid.uuid4().hex
        self.proc = subprocess.Popen(
            command(image, self.name),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(self.proc.stdout, selectors.EVENT_READ)
                if not sel.select(45) or self.proc.stdout.readline(80) != b"SEARCH_READY\n":
                    raise RuntimeError("Offline search container failed to start")
        except BaseException:
            self.close()
            raise

    def call(self, name, args, seconds):
        proc = self.proc
        data = memoryview(args["code"].encode())
        output = bytearray()
        end = time.monotonic() + seconds
        os.set_blocking(proc.stdin.fileno(), False)
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdin, selectors.EVENT_WRITE)
            sel.register(proc.stdout, selectors.EVENT_READ)
            while True:
                if time.monotonic() >= end:
                    return {"timed_out": True, "error": "Search time limit reached"}
                for key, _ in sel.select(max(0, end - time.monotonic())):
                    if key.fileobj is proc.stdin:
                        try:
                            data = data[os.write(proc.stdin.fileno(), data) :]
                        except BlockingIOError:
                            continue
                        if not data:
                            sel.unregister(proc.stdin)
                            proc.stdin.close()
                    else:
                        chunk = os.read(proc.stdout.fileno(), 4096)
                        if not chunk:
                            code = proc.wait(timeout=5)
                            if code in (125, 126, 127) or code < 0:
                                raise RuntimeError("Search container lost")
                            return {"exit_code": code, "output": output.decode(errors="replace")}
                        output.extend(chunk)
                        if len(output) > 12000:
                            return {
                                "truncated": True,
                                "output": output[:12000].decode(errors="replace"),
                            }

    def close(self):
        proc = self.proc
        try:
            if proc.poll() is None:
                # No other slot shares this UUID. A timeout must retire the entire process tree.
                removed = subprocess.run(
                    ["docker", "rm", "-f", self.name], capture_output=True, timeout=15, check=False
                )
                if removed.returncode and not any(
                    msg in removed.stderr
                    for msg in (
                        b"No such container",
                        b"already in progress",
                        b"already being removed",
                    )
                ):
                    raise RuntimeError("Could not retire search container")
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
            proc.stdout.close()
            proc.stdin.close()
