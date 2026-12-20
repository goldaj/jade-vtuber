"""Allow the owner's single registered Tailscale Android peer on this PC."""

from __future__ import annotations

import argparse
import ipaddress
import json
from pathlib import Path
import secrets
import subprocess


def addresses(status):
    peers = [
        p
        for p in status["Peer"].values()
        if p.get("OS", "").lower() == "android"
        and p.get("UserID") == status["Self"]["UserID"]
        and not p.get("Expired")
        and not p.get("Tags")
    ]
    if len(peers) != 1:
        raise ValueError("Un seul téléphone Android du propriétaire doit être identifié pour ce jumelage.")
    result = [str(ipaddress.ip_address(a)) for a in peers[0]["TailscaleIPs"]]
    if not result:
        raise ValueError("Téléphone sans adresse privée.")
    return sorted(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--revoke", action="store_true")
    args = parser.parse_args()
    root = args.private_dir.resolve(strict=True)
    if root.is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Le dossier privé doit rester hors du dépôt.")
    dest = root / "android-peer.json"
    if args.revoke:
        dest.unlink(missing_ok=True)
        print("Accès automatique Android révoqué.")
        return
    status = json.loads(subprocess.check_output(["tailscale", "status", "--json"], timeout=12))
    grant = {"addresses": addresses(status), "grant": secrets.token_hex(16)}
    staging = root / ("android-peer-" + secrets.token_hex(6) + ".tmp")
    with staging.open("x", encoding="utf-8") as file:
        json.dump(grant, file)
    staging.replace(dest)
    print("Un téléphone Android du propriétaire autorisé. Aucun code à saisir.")


if __name__ == "__main__":
    main()
