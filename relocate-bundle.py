#!/usr/bin/env python3
"""Assemble a 100% standalone, relocatable Synology DSM 7.2+ /bundle payload."""

from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    silo_src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/usr/local/bin/silo")
    if not silo_src.is_file():
        raise SystemExit(f"Silo binary not found at {silo_src}")

    pg_major = os.environ.get("PG_MAJOR", "18")
    bundle = Path("/bundle")
    bin_dir = bundle / "bin"
    ffmpeg_bin = bundle / "ffmpeg" / "bin"
    pg_bin = bundle / "pgsql" / "usr" / "lib" / "postgresql" / pg_major / "bin"
    pg_lib = bundle / "pgsql" / "usr" / "lib" / "postgresql" / pg_major / "lib"
    pg_share = bundle / "pgsql" / "usr" / "share" / "postgresql" / pg_major
    rt_lib = bundle / "runtime" / "lib"
    rt_locale = bundle / "runtime" / "locale"
    rt_gconv = bundle / "runtime" / "gconv"
    rt_certs = bundle / "runtime" / "certs"
    rt_fonts = bundle / "runtime" / "fonts"

    for d in (bin_dir, ffmpeg_bin, pg_bin, pg_lib, rt_lib, rt_locale, rt_certs, rt_fonts):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Keep Go CGO binary 100% unmodified as bin/silo.bin (patchelf corrupts Go's
    # .gopclntab offsets) and launch it via bundled ld-linux --inhibit-cache.
    shutil.copy2(silo_src, bin_dir / "silo.bin")
    os.chmod(bin_dir / "silo.bin", 0o755)

    for tool in ("ffmpeg", "ffprobe"):
        candidates = [
            Path(f"/opt/silo-ffmpeg/bin/{tool}"),
            Path(f"/usr/lib/jellyfin-ffmpeg/{tool}"),
        ]
        which_path = shutil.which(tool)
        if which_path:
            candidates.append(Path(which_path))
        src_tool = next((p for p in candidates if p.is_file()), None)
        if src_tool is None:
            raise SystemExit(f"{tool} not found in any expected location: {candidates}")
        shutil.copy2(src_tool, ffmpeg_bin / tool)

    pg_src_bin = Path(f"/usr/lib/postgresql/{pg_major}/bin")
    for tool in ("postgres", "initdb", "pg_ctl", "psql", "pg_isready", "pg_dump", "pg_restore"):
        shutil.copy2(pg_src_bin / tool, pg_bin / tool)

    # 2. Copy PostgreSQL server modules + dereferenced share (includes timezone -> /usr/share/zoneinfo)
    pg_src_lib = Path(f"/usr/lib/postgresql/{pg_major}/lib")
    for so_file in pg_src_lib.glob("*.so"):
        shutil.copy2(so_file, pg_lib / so_file.name)

    shutil.copytree(f"/usr/share/postgresql/{pg_major}", pg_share, symlinks=False)

    # 3. Copy multiarch glibc NSS modules, gconv, CA bundle, and Noto fonts
    multiarch_dirs = [Path(p) for p in glob.glob("/lib/*-linux-gnu") + glob.glob("/usr/lib/*-linux-gnu")]
    for extra_lib_dir in ("/opt/silo-ffmpeg/lib", "/usr/lib/jellyfin-ffmpeg/lib"):
        if Path(extra_lib_dir).is_dir():
            multiarch_dirs.insert(0, Path(extra_lib_dir))

    ld_env = os.environ.copy()
    ld_env["LD_LIBRARY_PATH"] = ":".join(str(d) for d in multiarch_dirs if d.is_dir())

    interp_out = subprocess.check_output(["patchelf", "--print-interpreter", str(bin_dir / "silo.bin")], text=True).strip()
    interp_real = os.path.realpath(interp_out)
    interp_name = os.path.basename(interp_out)
    shutil.copy2(interp_real, rt_lib / interp_name)
    os.chmod(rt_lib / interp_name, 0o755)

    dsm_rt_lib = "/var/packages/silo/target/runtime/lib"
    dsm_interp = f"{dsm_rt_lib}/{interp_name}"

    silo_wrapper = bin_dir / "silo"
    silo_wrapper.write_text(
        f"""#!/bin/sh
exec "{dsm_interp}" \\
    --inhibit-cache \\
    --library-path "{dsm_rt_lib}" \\
    --argv0 "$0" \\
    "/var/packages/silo/target/bin/silo.bin" "$@"
""",
        encoding="utf-8",
    )
    os.chmod(silo_wrapper, 0o755)

    # Provide a tiny locale helper for minimal BusyBox/DSM environments lacking /usr/bin/locale
    locale_shim = bin_dir / "locale"
    locale_shim.write_text(
        """#!/bin/sh
if [ "${1:-}" = "-a" ]; then
    printf 'C\nPOSIX\nC.UTF-8\nen_US.UTF-8\nen_US.utf8\n'
    exit 0
fi
printf 'LANG=en_US.UTF-8\nLC_ALL=en_US.UTF-8\n'
""",
        encoding="utf-8",
    )
    os.chmod(locale_shim, 0o755)

    for d in multiarch_dirs:
        for pattern in ("libnss_*.so*", "libresolv.so*", "libgcc_s.so*", "libstdc++.so*"):
            for match in d.glob(pattern):
                target = rt_lib / match.name
                if not target.exists():
                    shutil.copy2(os.path.realpath(match), target)
        gconv_src = d / "gconv"
        if gconv_src.is_dir() and not rt_gconv.exists():
            shutil.copytree(gconv_src, rt_gconv, symlinks=False)

    # 4. Walk ldd across all executables (including silo.bin) and PostgreSQL .so plugins iteratively
    roots = (
        [bin_dir / "silo.bin"]
        + list(ffmpeg_bin.glob("*"))
        + list(pg_bin.glob("*"))
        + list(pg_lib.glob("*.so"))
    )

    ldd_re = re.compile(r"^\s*([^\s]+)\s*=>\s*([^\s]+)\s+\(0x")
    seen: set[Path] = set()
    queue = list(roots) + list(rt_lib.glob("*.so*"))

    while queue:
        item = queue.pop()
        if item in seen:
            continue
        seen.add(item)
        proc = subprocess.run(["ldd", str(item)], env=ld_env, capture_output=True, text=True)
        if proc.returncode != 0:
            continue
        for line in proc.stdout.splitlines():
            m = ldd_re.match(line)
            if not m:
                continue
            soname, resolved = m.group(1), m.group(2)
            if resolved == "not" or not os.path.exists(resolved):
                continue
            dest = rt_lib / os.path.basename(soname)
            if not dest.exists():
                shutil.copy2(os.path.realpath(resolved), dest)
                queue.append(dest)

    # 5. Generate directory-mode UTF-8 locales for glibc LOCPATH
    for loc, charmap in (("en_US", "UTF-8"), ("C", "UTF-8")):
        out_dir = rt_locale / f"{loc}.{charmap}"
        subprocess.run(["localedef", "--no-archive", "-i", loc, "-f", charmap, str(out_dir)], check=True)
        alias = rt_locale / f"{loc}.utf8"
        if not alias.exists():
            alias.symlink_to(f"{loc}.{charmap}")

    # 6. Copy CA certificates, zoneinfo, and fontconfig
    shutil.copy2("/etc/ssl/certs/ca-certificates.crt", rt_certs / "ca-certificates.crt")
    if Path("/usr/share/zoneinfo").is_dir():
        shutil.copytree("/usr/share/zoneinfo", bundle / "runtime" / "zoneinfo", symlinks=False)
    for font in glob.glob("/usr/share/fonts/truetype/noto/*.ttf"):
        shutil.copy2(font, rt_fonts / os.path.basename(font))
    (rt_fonts / "fonts.conf").write_text(
        """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>/var/packages/silo/target/runtime/fonts</dir>
  <cachedir>/var/packages/silo/var/cache/fontconfig</cachedir>
</fontconfig>
""",
        encoding="utf-8",
    )

    # 7. Patch ELF PT_INTERP and DT_RPATH on C executables & non-glibc shared libraries only
    # (silo.bin stays untouched so Go's runtime pclntab stays 100% intact).
    glibc_prefixes = (
        "ld-linux",
        "libc.so",
        "libm.so",
        "libdl.so",
        "libpthread.so",
        "librt.so",
        "libresolv.so",
        "libnss_",
        "libBrokenLocale.so",
        "libanl.so",
        "libutil.so",
        "libmemusage.so",
        "libpcprofile.so",
    )

    for exe in list(ffmpeg_bin.glob("*")) + list(pg_bin.glob("*")):
        os.chmod(exe, 0o755)
        subprocess.run(
            ["patchelf", "--set-interpreter", dsm_interp, "--force-rpath", "--set-rpath", dsm_rt_lib, str(exe)],
            check=True,
        )

    for so in list(pg_lib.glob("*.so")) + list(rt_lib.glob("*.so*")):
        if so.is_symlink():
            continue
        if any(so.name.startswith(pfx) for pfx in glibc_prefixes):
            continue
        os.chmod(so, 0o755)
        subprocess.run(["patchelf", "--force-rpath", "--set-rpath", dsm_rt_lib, str(so)], check=True)

    print(f"Bundled {len(list(rt_lib.iterdir()))} shared libraries, interpreter={dsm_interp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
