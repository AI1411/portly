import os
import subprocess as sp
import tempfile
from pathlib import Path

exe = Path(__file__).resolve().with_name("portly")


def run(*args, code=0, **opts):
    p = sp.run([exe, *args], capture_output=True, text=True, timeout=10, **opts)
    assert p.returncode == code, (p.returncode, p.stdout, p.stderr)
    return p.stdout + p.stderr


with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    import socket

    run("who", "65536", code=2)
    with socket.socket() as s:
        port = int(run("free"))
        s.bind(("127.0.0.1", port))
        s.listen()
        dup = s.dup()
        out = run("who", str(port))
        assert str(os.getpid()) in out and len(out.splitlines()) == 2
        dup.close()
    if socket.has_ipv6:
        with socket.socket(socket.AF_INET6) as s:
            s.bind(("::1", 0))
            s.listen()
            assert "::1" in run("who", str(s.getsockname()[1]))
print("CLI checks passed")
