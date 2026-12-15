# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Baja yt-dlp y deno para Mac (chip Apple) y los deja en <carpeta>/yt-dlp y <carpeta>/deno.

    python mac/binarios.py bin

yt-dlp: la lista de huellas tiene que estar firmada por yt-dlp (la misma comprobación que hace la app
al actualizarlo, app/pgpverify.py) y el zip tiene que coincidir con esa huella.
deno: el zip tiene que coincidir con la huella fijada acá (la que publica deno para esa versión)."""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import pgpverify  # noqa: E402

YTDLP = "2026.11.23"                     # la misma que usa la versión de Windows
DENO = "2.9.8"
DENO_SHA = "9f0bf660393da2eaff044cdc7444cb08c73f235849b61d224d825a194ce7c98e"


def bajar(url, dest=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "yotengo-build"}), timeout=120) as r:
        data = r.read()
    if dest:
        Path(dest).write_bytes(data)
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="yotengo-bin-"))

    rel = f"https://github.com/yt-dlp/yt-dlp/releases/download/{YTDLP}"
    sums, sig = bajar(f"{rel}/SHA2-256SUMS"), bajar(f"{rel}/SHA2-256SUMS.sig")
    if not pgpverify.verify(sums, sig):
        sys.exit("ERROR: la firma de yt-dlp no es válida")
    want = next(ln.split()[0].lower() for ln in sums.decode().splitlines() if ln.strip().endswith(" yt-dlp_macos.zip"))
    z = bajar(f"{rel}/yt-dlp_macos.zip", tmp / "yt-dlp_macos.zip")
    if sha(z) != want:
        sys.exit("ERROR: la huella de yt-dlp no coincide")
    shutil.rmtree(out / "yt-dlp", ignore_errors=True)
    # ditto (de macOS) respeta los permisos de "ejecutable" que guarda el zip
    subprocess.run(["ditto", "-x", "-k", str(tmp / "yt-dlp_macos.zip"), str(out / "yt-dlp")], check=True)
    print("yt-dlp", YTDLP, want)

    z = bajar(f"https://github.com/denoland/deno/releases/download/v{DENO}/deno-aarch64-apple-darwin.zip",
              tmp / "deno.zip")
    if sha(z) != DENO_SHA:
        sys.exit("ERROR: la huella de deno no coincide")
    subprocess.run(["ditto", "-x", "-k", str(tmp / "deno.zip"), str(tmp / "deno")], check=True)
    (out / "deno").unlink(missing_ok=True)
    shutil.move(str(tmp / "deno" / "deno"), str(out / "deno"))
    print("deno", DENO, DENO_SHA)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bin")
