#!/usr/bin/env python3
"""Generate and optionally serve a Synology DSM 7.2+ Package Center repository feed.

Handles both GET and POST requests on `/` (Synology Package Center sends POST
form-encoded device metadata when refreshing Package Sources) and serves `.spk`
archives plus 72px/256px package icons over HTTP/HTTPS.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import http.server
import json
import pathlib
import tarfile


def parse_info(raw: str) -> dict[str, str]:
    info: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        info[k.strip()] = v.strip().strip('"')
    return info


def inspect_spk(spk_path: pathlib.Path, base_download_url: str, dist_dir: pathlib.Path) -> dict:
    md5_hex = hashlib.md5(spk_path.read_bytes()).hexdigest()
    size_bytes = spk_path.stat().st_size
    base = base_download_url.rstrip("/")

    with tarfile.open(spk_path, "r:*") as tf:
        info_member = tf.extractfile("INFO")
        if info_member is None:
            raise ValueError(f"{spk_path} is missing INFO")
        info = parse_info(info_member.read().decode("utf-8"))

        thumbs: list[str] = []
        for icon_name in ("PACKAGE_ICON.PNG", "PACKAGE_ICON_256.PNG"):
            try:
                icon_file = tf.extractfile(icon_name)
                if icon_file is not None:
                    (dist_dir / icon_name).write_bytes(icon_file.read())
                    thumbs.append(f"{base}/{icon_name}")
            except KeyError:
                continue

    return {
        "package": info.get("package", "silo"),
        "version": info["version"],
        "dname": info.get("displayname", "Silo"),
        "desc": info.get("description", ""),
        "link": f"{base}/{spk_path.name}",
        "md5": md5_hex,
        "size": size_bytes,
        "arch": info.get("arch", "x86_64"),
        "os_min_ver": info.get("os_min_ver", "7.2-64570"),
        "maintainer": info.get("maintainer", "Liquid Monks"),
        "maintainer_url": info.get("maintainer_url", ""),
        "distributor": info.get("distributor", "Liquid Monks"),
        "distributor_url": info.get("distributor_url", ""),
        "support_url": info.get("support_url", ""),
        "thirdparty": True,
        "qinst": False,
        "qupgrade": False,
        "qstart": True,
        "thumbnail": thumbs,
    }


class SpkSourceHandler(http.server.SimpleHTTPRequestHandler):
    index_bytes: bytes = b"{}"

    def _serve_feed(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(self.index_bytes)))
        self.end_headers()
        self.wfile.write(self.index_bytes)

    def do_GET(self) -> None:
        path_only = self.path.split("?", 1)[0]
        if path_only in ("/", "/packages.json", "/packages-dsm7.json"):
            self._serve_feed()
            return
        super().do_GET()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length > 0:
            _ = self.rfile.read(min(length, 65536))
        self._serve_feed()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & serve Synology DSM 7 Package Source feed.")
    parser.add_argument("--dist-dir", required=True, help="Directory containing silo-*.spk files")
    parser.add_argument("--base-url", required=True, help="Public HTTPS base URL hosting the .spk files")
    parser.add_argument("--output", required=True, help="Output JSON path (e.g. dist/packages-dsm7.json)")
    parser.add_argument("--serve", default="", help="Optional host:port to serve feed + .spk files")
    args = parser.parse_args()

    dist_dir = pathlib.Path(args.dist_dir).resolve()
    packages = [inspect_spk(spk, args.base_url, dist_dir) for spk in sorted(dist_dir.glob("*.spk"))]
    if not packages:
        raise SystemExit(f"No .spk files found in {dist_dir}")

    payload = json.dumps({"packages": packages}, indent=2).encode("utf-8") + b"\n"
    out_path = pathlib.Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(payload)
    print(f"Wrote {len(packages)} package entry(ies) to {out_path}")

    if args.serve:
        host, port_s = args.serve.rsplit(":", 1)
        handler_cls = functools.partial(SpkSourceHandler, directory=str(dist_dir))
        SpkSourceHandler.index_bytes = payload
        srv = http.server.ThreadingHTTPServer((host, int(port_s)), handler_cls)
        print(f"Serving Synology Package Source on http://{host}:{port_s} -> {dist_dir}")
        srv.serve_forever()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
