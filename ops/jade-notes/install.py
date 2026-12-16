"""Install the private Jade notebook on an already configured systemd host.

Run from the public checkout with the operator's usual SSH configuration.
Sends neither the PC environment nor the mobile token to the host.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

UNITS = ("jadenotes.slice", "jade-notes.socket", "jade-notes.service", "jade-notes-route.service")
ENABLE = ("jade-notes.socket", "jade-notes-route.service")
UNIT_PATH = Path("/etc/systemd/system")
APP = Path("/opt/jade-notes")
CONF = Path("/etc/jade-notes")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def execute(*args, check=True):
    result = subprocess.run(args, timeout=30, capture_output=True, check=False)
    require(not check or result.returncode == 0, "Failed: " + args[0] + " " + args[1])
    return result.stdout.decode().strip()


def serve():
    return json.loads(execute("tailscale", "serve", "status", "--json") or "{}")


def route(status):
    return "9443" in (status.get("TCP") or {})


def same_others(old, new):
    # The new entry must be an ephemeral foreground route only.
    old_fg = old.get("Foreground") or {}
    fg = new.get("Foreground") or {}
    original = {key: value for key, value in old.items() if key != "Foreground"}
    after = {key: value for key, value in new.items() if key != "Foreground"}
    additions = [v for k, v in fg.items() if k not in old_fg]
    return (original == after and all(fg.get(k) == v for k, v in old_fg.items())
            and len(additions) == 1 and route(additions[0])
            and not additions[0].get("AllowFunnel") and
            "http://127.0.0.1:19843" in json.dumps(additions[0]))


def install(files, verifiers):
    """First install only. Refuse collisions and undo only our own changes."""
    import shutil
    import socket
    require(os.geteuid() == 0 and not os.getenv("LISTEN_FDS"), "Administrator required")
    require(set(files) == {*UNITS, "jade_relay.py"}, "Unexpected files")
    require(set(verifiers) == {"owner", "origin", "proof"} and all(
        re.fullmatch(r"[a-f0-9]{64}", v) for v in verifiers.values()), "Invalid verifiers")
    old = serve()
    require(not old.get("AllowFunnel") and not route(old)
            and not any(route(v) for v in (old.get("Foreground") or {}).values()),
            "Route unavailable")
    for path in (CONF, APP, Path("/var/lib/jade-notes"), Path("/var/lib/private/jade-notes")):
        require(not os.path.lexists(path), "Notebook already provisioned")
    for unit in UNITS:
        state = execute("systemctl", "show", unit, "-p", "FragmentPath", "-p", "DropInPaths",
                        "-p", "ActiveState", "--value", check=False)
        require(state.strip() == "inactive" and not os.path.lexists(UNIT_PATH / unit),
                "Unit already in use: " + unit)
    with socket.socket() as test:
        test.bind(("127.0.0.1", 19843))
    memory = Path("/proc/meminfo").read_text("ascii")
    available = next(int(v.split()[1]) for v in memory.splitlines() if v.startswith("MemAvailable:"))
    cpus = len(os.sched_getaffinity(0))
    one, five, _ = os.getloadavg()
    require(one < cpus and five < cpus * .8 and available >= 1500 * 1024
            and shutil.disk_usage("/var/lib").free > 2 * 2**30, "Insufficient headroom")
    added = []
    enabled = False
    os.umask(0o022)

    def put(path, data):
        with path.open("x", encoding="utf-8") as output:
            added.append(path)
            output.write(data)

    try:
        for folder, mode in ((CONF, 0o700), (APP, 0o755)):
            folder.mkdir(mode=mode)
            added.append(folder)
        put(CONF / "verifiers", json.dumps(verifiers))
        (CONF / "verifiers").chmod(0o600)
        put(APP / "jade_relay.py", files["jade_relay.py"])
        for unit in UNITS:
            put(UNIT_PATH / unit, files[unit])
        execute("systemctl", "daemon-reload")
        enabled = True
        execute("systemctl", "enable", "--now", *ENABLE)
        for _ in range(12):
            time.sleep(.5)
            if same_others(old, serve()):
                break
        else:
            raise RuntimeError("Could not verify the additional private route")
        group = Path("/sys/fs/cgroup/jadenotes.slice")
        quota, period = map(int, (group / "cpu.max").read_text().split())
        require(quota * 20 <= period and int((group / "memory.max").read_text()) <= 80 * 2**20
                and (group / "memory.swap.max").read_text().strip() == "0"
                and int((group / "pids.max").read_text()) <= 32, "Resource limits missing")
        print("Installed. Prior routes unchanged. CPU, memory, swap and task caps verified.")
    except Exception:
        if enabled:
            execute("systemctl", "disable", "--now", *ENABLE, check=False)
            execute("systemctl", "stop", "jade-notes.service", check=False)
        for path in reversed(added):
            if path in (APP, CONF):
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
        execute("systemctl", "daemon-reload", check=False)
        require(serve() == old, "Check private Serve status after rollback")
        raise


def package(env, target):
    require(re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net:9443", target),
            "Use the private HTTPS origin on port 9443")
    directory = Path(__file__).resolve().parent
    files = {name: (directory / name).read_text("utf-8") for name in UNITS}
    files["jade_relay.py"] = (directory.parents[1] / "tools/jade_relay.py").read_text("utf-8")
    secret = env["JADE_MOBILE_TOKEN"]
    origin = env["JADE_MOBILE_PUBLIC_ORIGIN"].lower().removesuffix(":443")
    require(len(secret) >= 32 and origin.startswith("https://") and env["JADE_MOBILE_OWNER_LOGIN"],
            "Missing mobile configuration")
    proof = hmac.new(secret.encode(), ("jade-notes-v1/access/" + target).encode(), "sha256").hexdigest()
    items = {"owner": env["JADE_MOBILE_OWNER_LOGIN"].strip().casefold(),
             "origin": origin, "proof": "Bearer " + proof}
    digests = {key: hashlib.sha256(value.encode()).hexdigest() for key, value in items.items()}
    code = Path(__file__).read_text("utf-8").split('\nif __name__ == "__main__":', 1)[0]
    return (code + "\ninstall(" + repr(files) + ", " + repr(digests) + ")\n").encode()


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "--install" or not re.fullmatch(r"[A-Za-z0-9._@][A-Za-z0-9._@-]+", sys.argv[2]):
        raise SystemExit("install.py --install SSH_ALIAS PRIVATE_HTTPS_ORIGIN")
    data = package(os.environ, sys.argv[3])
    subprocess.run(["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                    "-o", "ClearAllForwardings=yes", sys.argv[2], "sudo -n -- /usr/bin/python3 -I -"],
                   input=data, timeout=100, check=True)
