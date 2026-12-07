"""Copy custom_components/govee_lan_scenes to the maintainer's Home Assistant over SSH (needs ../credentials).

Usage: py -3.12 tools/deploy_ha.py            copy only
       py -3.12 tools/deploy_ha.py --restart  copy, check the configuration, restart Home Assistant
"""

import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "credentials"))
from credentials import cred  # noqa: E402

import paramiko  # noqa: E402

SRC = ROOT / "custom_components" / "govee_lan_scenes"


def _tar() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for path in sorted(SRC.rglob("*")):
            if "__pycache__" in path.parts or path.is_dir():
                continue
            tar.add(path, arcname=f"govee_lan_scenes/{path.relative_to(SRC).as_posix()}")
    return buf.getvalue()


def _api(path: str) -> str:
    req = urllib.request.Request(
        cred("HA_URL").rstrip("/") + path, data=b"{}", method="POST",
        headers={"Authorization": "Bearer " + cred("HA_TOKEN"), "Content-Type": "application/json"},
    )
    return urllib.request.urlopen(req, timeout=120).read().decode()


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(cred("SSH_HOST"), port=int(cred("SSH_PORT", "22")), username=cred("SSH_USER"),
                   password=cred("SSH_PASSWORD"), timeout=15)
    cmd = ("sudo -n rm -rf /config/custom_components/govee_lan_scenes && "
           "sudo -n tar -xf - -C /config/custom_components/ && "
           "sudo -n find /config/custom_components/govee_lan_scenes -type f | wc -l")
    stdin, stdout, stderr = client.exec_command(cmd)
    stdin.write(_tar())
    stdin.channel.shutdown_write()
    print("files on HA:", stdout.read().decode().strip(), stderr.read().decode().strip())
    client.close()
    if "--restart" in sys.argv:
        check = json.loads(_api("/api/config/core/check_config"))
        print("check_config:", check)
        if check.get("result") != "valid":
            sys.exit("configuration invalid, no restart")
        _api("/api/services/homeassistant/restart")
        print("restart requested")


if __name__ == "__main__":
    main()
