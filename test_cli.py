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
    root = Path("proc")
    (root / "net").mkdir(parents=True)
    try:
        mod["listeners"](root, 0)
    except OSError:
        pass
    else:
        raise AssertionError("missing tables")
    (root / "net/tcp").write_text("header\n 0: 0100007F:0BB8 0 0A 0 0 0 0 0 123\n")
    assert mod["listeners"](root, 3000) == [(3000, "127.0.0.1", 123)]
    (root / "uptime").write_text("100 200")
    for pid in ["123", "124"]:
        folder = root / pid
        (folder / "fd").mkdir(parents=True)
        (folder / "fd/4").symlink_to("socket:[123]")
        (folder / "stat").write_text("1 (node) S " + "0 " * 19)
        (folder / "comm").write_text("node")
    assert set(mod["owners"](root)[123]) == {123, 124}
    from unittest.mock import Mock, patch

    assert mod["target"](root, 3000) is None
    run("kill", "3000", stdin=sp.DEVNULL, code=3)
    with (
        patch("time.sleep", side_effect=[None, None, None, KeyboardInterrupt]),
        patch.dict(
            mod["watch"].__globals__,
            snapshot=Mock(
                side_effect=[{(1, "ip", 2, 3)}, OSError(), {(1, "ip", 2, 3)}, set()]
            ),
        ),
        patch("builtins.print") as log,
    ):
        try:
            mod["watch"](root)
        except KeyboardInterrupt:
            pass
        assert [c.args[0] for c in log.call_args_list if c.args[0] in ["+", "-"]] == [
            "+",
            "-",
        ]
    with (
        patch("sys.stdin.isatty", return_value=True),
        patch("builtins.input", return_value="123"),
        patch("os.pidfd_open", return_value=42),
        patch("os.close"),
        patch("signal.pidfd_send_signal") as send,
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
        assert mod["terminate"](root, 3000) == 3 and not send.called
        assert mod["terminate"](root, 3000) == 0
        send.assert_called_once()
print("CLI checks passed")
