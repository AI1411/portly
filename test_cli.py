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
    import runpy

    mod = runpy.run_path(str(exe))
    from unittest.mock import Mock, patch

    rows = mod["parse"](
        "p123\nctest\nu501\nn127.0.0.1:3000\nn127.0.0.1:3000\np124\nctest\nu501\nn[::1]:3000\n",
        3000,
    )
    assert len(rows) == 2
    with patch.dict(mod["target"].__globals__, listeners=lambda port: rows):
        assert mod["target"](3000) is None
    run("kill", "3000", stdin=sp.DEVNULL, code=3)
    with (
        patch("time.sleep", side_effect=[None, None, None, KeyboardInterrupt]),
        patch.dict(
            mod["watch"].__globals__,
            snapshot=Mock(
                side_effect=[
                    {(1, "ip", 2, 3, "test")},
                    OSError(),
                    {(1, "ip", 2, 3, "test")},
                    set(),
                ]
            ),
        ),
        patch("builtins.print") as log,
    ):
        try:
            mod["watch"]()
        except KeyboardInterrupt:
            pass
        assert [c.args[0] for c in log.call_args_list if c.args[0] in ["+", "-"]] == [
            "+",
            "-",
        ]
    with (
        patch("sys.stdin.isatty", return_value=True),
        patch("builtins.input", return_value="123"),
        patch("os.kill") as send,
        patch.dict(
            mod["terminate"].__globals__,
            target=Mock(
                side_effect=[
                    (123, 1, [], "test"),
                    None,
                    (123, 1, [], "test"),
                    (123, 1, [], "test"),
                ]
            ),
        ),
    ):
        assert mod["terminate"](3000) == 3 and not send.called
        assert mod["terminate"](3000) == 0
        send.assert_called_once()
print("CLI checks passed")

with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    run("free", "--range", "10-1", code=2)
    assert "No visible" in run("--name", "no-such-xyz-987", code=1)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        port = str(sock.getsockname()[1])
        span = port + "-" + port
        run("free", "--range", span, code=1)
    assert run("free", "--range", span).strip() == port
    assert port in run("who", port, code=1)
    run("watch", "--port", "0", code=2)
    with (
        patch.dict(mod["target"].__globals__, listeners=lambda port: []),
        patch("builtins.print") as log,
    ):
        assert mod["target"](1234) is None and "who 1234" in log.call_args.args[0]
