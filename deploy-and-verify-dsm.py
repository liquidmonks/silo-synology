#!/usr/bin/env python3
"""Deploy and live-verify a native Silo .spk on a Synology DSM 7.2+ NAS over HTTPS DSM Web API.

Uses official Synology DSM APIs (SYNO.API.Auth, SYNO.FileStation.Upload, and a
self-cleaning one-shot SYNO.Core.TaskScheduler verification pass) so SSH never
needs to be enabled on the NAS. Credentials are read strictly from environment
variables or interactive hidden prompt and are never printed or written to disk.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import pathlib
import ssl
import sys
import time
import urllib.parse
import urllib.request
import uuid


class DsmClient:
    def __init__(self, base_url: str, verify_tls: bool = False) -> None:
        self.base_url = base_url.rstrip("/")
        self.sid: str | None = None
        self.syno_token: str | None = None
        self.ctx = ssl.create_default_context()
        if not verify_tls:
            self.ctx.check_hostname = False
            self.ctx.verify_mode = ssl.CERT_NONE

    def call(
        self,
        api: str,
        version: int,
        method: str,
        params: dict[str, str] | None = None,
        post: bool = False,
        path: str = "entry.cgi",
    ) -> dict:
        q: dict[str, str] = {"api": api, "version": str(version), "method": method}
        if params:
            q.update(params)
        if self.sid:
            q["_sid"] = self.sid

        headers: dict[str, str] = {}
        if self.syno_token:
            headers["X-SYNO-TOKEN"] = self.syno_token

        url = f"{self.base_url}/webapi/{path}"
        if post:
            data = urllib.parse.urlencode(q).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        else:
            req = urllib.request.Request(f"{url}?{urllib.parse.urlencode(q)}", headers=headers, method="GET")

        with urllib.request.urlopen(req, context=self.ctx, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if not payload.get("success"):
            raise RuntimeError(f"{api}.{method} failed: {json.dumps(payload.get('error'))}")
        return payload.get("data") or {}

    def login(self, account: str, password: str, otp_code: str = "") -> None:
        params = {
            "account": account,
            "passwd": password,
            "session": "SiloSpkDeploy",
            "format": "sid",
            "enable_syno_token": "yes",
        }
        if otp_code:
            params["otp_code"] = otp_code
        data = self.call("SYNO.API.Auth", 6, "login", params=params, post=True, path="auth.cgi")
        self.sid = data["sid"]
        self.syno_token = data.get("synotoken")

    def logout(self) -> None:
        if not self.sid:
            return
        try:
            self.call("SYNO.API.Auth", 6, "logout", {"session": "SiloSpkDeploy"}, path="auth.cgi")
        except Exception:
            pass
        self.sid = None

    def upload_file(self, dest_folder_path: str, local_file: pathlib.Path) -> None:
        boundary = f"----SiloSpkBoundary{uuid.uuid4().hex}"
        q = {"api": "SYNO.FileStation.Upload", "version": "2", "method": "upload"}
        if self.sid:
            q["_sid"] = self.sid
        url = f"{self.base_url}/webapi/entry.cgi?{urllib.parse.urlencode(q)}"

        parts: list[bytes] = []

        def add_field(name: str, val: str) -> None:
            parts.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode("utf-8")
            )

        add_field("path", dest_folder_path)
        add_field("create_parents", "true")
        add_field("overwrite", "true")

        file_bytes = local_file.read_bytes()
        parts.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{local_file.name}"\r\nContent-Type: application/octet-stream\r\n\r\n'
            ).encode("utf-8")
            + file_bytes
            + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(parts)

        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
        if self.syno_token:
            headers["X-SYNO-TOKEN"] = self.syno_token

        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, context=self.ctx, timeout=300) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if not payload.get("success"):
            raise RuntimeError(f"FileStation.Upload failed: {json.dumps(payload.get('error'))}")

    def download_text(self, nas_path: str) -> str:
        q = {
            "api": "SYNO.FileStation.Download",
            "version": "2",
            "method": "download",
            "path": json.dumps([nas_path]),
            "mode": '"download"',
        }
        if self.sid:
            q["_sid"] = self.sid
        headers = {"X-SYNO-TOKEN": self.syno_token} if self.syno_token else {}
        req = urllib.request.Request(f"{self.base_url}/webapi/entry.cgi?{urllib.parse.urlencode(q)}", headers=headers)
        with urllib.request.urlopen(req, context=self.ctx, timeout=60) as resp:
            return resp.read().decode("utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy & verify native Silo .spk on Synology DSM 7.2+.")
    parser.add_argument("--dsm-url", default="https://diskstation.local:5001", help="Synology DSM HTTPS URL")
    parser.add_argument("--spk", required=True, help="Path to built silo-*.spk")
    parser.add_argument("--share-path", default="/public", help="Temporary FileStation staging folder")
    parser.add_argument("--volume-prefix", default="/volume1", help="Filesystem prefix for share-path")
    parser.add_argument("--media-share", default="media", help="DSM media shared folder name")
    parser.add_argument("--port", type=int, default=8090, help="HTTP port for Silo Web UI")
    args = parser.parse_args()

    spk_path = pathlib.Path(args.spk).resolve()
    if not spk_path.is_file():
        raise SystemExit(f"SPK not found: {spk_path}")

    account = os.environ.get("DSM_USER") or input("DSM admin username: ").strip()
    password = os.environ.get("DSM_PASS") or getpass.getpass("DSM admin password: ")
    otp = os.environ.get("DSM_OTP", "").strip()

    client = DsmClient(args.dsm_url)
    task_id: int | None = None
    run_tag = uuid.uuid4().hex[:8]
    fs_dir = args.share_path.rstrip("/")
    abs_dir = f"{args.volume_prefix.rstrip('/')}{fs_dir}"
    remote_spk_fs = f"{fs_dir}/{spk_path.name}"
    remote_spk_abs = f"{abs_dir}/{spk_path.name}"
    remote_log_fs = f"{fs_dir}/silo-native-verify-{run_tag}.log"
    remote_log_abs = f"{abs_dir}/silo-native-verify-{run_tag}.log"

    try:
        print(f"==> Authenticating with DSM at {args.dsm_url}...")
        client.login(account, password, otp)

        print(f"==> Uploading {spk_path.name} ({spk_path.stat().st_size // (1024 * 1024)} MiB) to {fs_dir}...")
        client.upload_file(fs_dir, spk_path)

        extra_vals = json.dumps(
            {
                "pkgwizard_media_share": args.media_share,
                "pkgwizard_port": str(args.port),
                "pkgwizard_enable_jf": "false",
                "pkgwizard_enable_abs": "false",
            }
        )
        script = "\n".join(
            [
                "#!/bin/sh",
                f'OUT="{remote_log_abs}"',
                'exec > "$OUT.tmp" 2>&1',
                'echo "=== 1. DSM & HARDWARE ==="',
                "cat /etc.defaults/VERSION || true",
                "uname -a || true",
                "grep -E '^(unique|upnpmodelname|platform_name|arch|pkgarch)=' /etc.defaults/synoinfo.conf || true",
                'echo "=== 2. SYNOPKG INSTALL ==="',
                f"synopkg install '{remote_spk_abs}' --extra-values '{extra_vals}'",
                'echo "=== 3. SYNOPKG START & STATUS ==="',
                "synopkg start silo",
                "synopkg status silo",
                'echo "=== 4. UNPRIVILEGED USER & PROCESS AUDIT ==="',
                "id silo || true",
                "ps -eo user:20,pid,comm,args | grep -E '[s]ilo|[p]ostgres' || true",
                'echo "=== 5. LIVE HEALTH & MAIN MENU CONFIG ==="',
                f"curl -fsS http://127.0.0.1:{args.port}/api/v1/health && echo ''",
                "cat /var/packages/silo/target/ui/config",
                'echo "=== DONE ==="',
                'mv "$OUT.tmp" "$OUT"',
            ]
        )

        print("==> Creating temporary one-shot verification task in DSM Task Scheduler...")
        created = client.call(
            "SYNO.Core.TaskScheduler.Root",
            4,
            "create",
            params={
                "name": f"silo_native_verify_{run_tag}",
                "real_owner": "root",
                "owner": "root",
                "enable": "false",
                "type": "script",
                "operation": script,
                "operation_type": "script",
            },
            post=True,
        )
        task_id = int(created["id"])
        client.call("SYNO.Core.TaskScheduler", 3, "run", params={"tasks": json.dumps([task_id])}, post=True)

        print("==> Waiting for synopkg install + PostgreSQL initdb + Silo migrations...")
        deadline = time.time() + 240
        report = ""
        while time.time() < deadline:
            time.sleep(4)
            try:
                report = client.download_text(remote_log_fs)
                if "=== DONE ===" in report:
                    break
            except Exception:
                continue

        if not report:
            raise RuntimeError("Timed out waiting for verification log on NAS.")
        print(report)
        return 0
    finally:
        if task_id is not None:
            try:
                client.call("SYNO.Core.TaskScheduler", 3, "delete", params={"tasks": json.dumps([task_id])}, post=True)
            except Exception:
                pass
        try:
            client.call(
                "SYNO.FileStation.Delete",
                2,
                "delete",
                params={"path": json.dumps([remote_spk_fs, remote_log_fs])},
                post=True,
            )
        except Exception:
            pass
        client.logout()


if __name__ == "__main__":
    sys.exit(main())
