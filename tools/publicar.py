# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Publica una versión de YO-Tengo en GitHub Releases, firmada. Así les llega el aviso a todos.

Antes: subí el número de versión (app\\main.py, app\\version.txt, installer.iss, LEEME), compilá
(pyinstaller y tools\\instaladores.py), probá el instalador, y subí el código con git push.

Uso, desde la carpeta del proyecto:
  python tools\\publicar.py --notas notas.txt

notas.txt: lo que trae la versión, en pocas líneas (se ve en "qué trae").

Qué hace:
  1. Comprueba que el número de versión coincida en todos lados y que el código esté subido.
  2. Calcula la huella SHA-256 de cada instalador y las firma con tu clave (te pide la contraseña).
  3. Archiva todo en versiones\\<versión>\\.
  4. Crea la versión v<versión> en GitHub con: YoTengo-Setup.exe, SHA256.txt, SHA256.txt.firma,
     los instaladores de cada módulo con MODULOS.txt y MODULOS.txt.firma, y fuentes-ffmpeg.zip. Las apps instaladas la encuentran sola al abrir.

Con --prueba CARPETA no toca GitHub ni versiones\\: deja los archivos de la versión en CARPETA."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "tools"))
import clave  # noqa: E402
import ed25519  # noqa: E402

REPO = "skybar10/YO-Tengo"
SETUP = "YoTengo-Setup.exe"
# uno por módulo (2.2). Sus huellas van en MODULOS.txt: SHA256.txt tiene que seguir con una sola, la del completo,
# porque las apps 2.0.2 y 2.1.0 rechazan cualquier otra cosa.
MODULOS = ("YoTengo-Link.exe", "YoTengo-Musica-libre.exe", "YoTengo-Sonidos.exe")


def die(msg):
    sys.exit(f"no se publicó nada: {msg}")


def run(*args, check=True):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        die(f"{' '.join(args[:3])} falló:\n{r.stderr.strip() or r.stdout.strip()}")
    return r


def version():
    v = re.search(r'^VERSION = "([\d.]+)"', (ROOT / "app" / "main.py").read_text(encoding="utf-8"), re.M).group(1)
    checks = {"installer.iss": f"AppVersion={v}", "app/version.txt": f"'ProductVersion', '{v}'", "LEEME.txt": f"YO-Tengo {v}"}
    for f, want in checks.items():
        if want not in (ROOT / f).read_text(encoding="utf-8"):
            die(f"{f} no dice la versión {v}.")
    return v


def signed_text(v, sha):
    """Lo que se firma: la versión y la huella. La app rechaza un archivo que no diga su misma versión."""
    return f"YO-Tengo {v}\n{sha}  {SETUP}\n".encode("utf-8")


def signed_mods(v, shas):
    """La lista firmada de los módulos; la app la lee al sumar link desde el "+"."""
    return (f"YO-Tengo {v} modulos\n" + "".join(f"{sha}  {name}\n" for name, sha in shas.items())).encode("utf-8")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description="publica una versión firmada de YO-Tengo")
    ap.add_argument("--notas", type=Path, help="archivo de texto con lo que trae la versión")
    ap.add_argument("--clave", type=Path, default=clave.KEY_FILE)
    ap.add_argument("--instalador", type=Path, default=ROOT / "out" / SETUP)
    ap.add_argument("--version", help="solo con --prueba: otro número (para simular una versión nueva)")
    ap.add_argument("--prueba", type=Path, help="no publicar: dejar los archivos en esta carpeta")
    a = ap.parse_args()

    v = a.version if (a.prueba and a.version) else version()
    setups = [a.instalador, *(a.instalador.parent / m for m in MODULOS)]
    for f in setups:
        if not f.is_file():
            die(f"no está {f}. compilá primero (tools\\instaladores.py).")
    newest = max(f.stat().st_mtime for f in (ROOT / "app").rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    if not a.prueba and min(f.stat().st_mtime for f in setups) < newest:
        die("hay un instalador más viejo que el código: recompilá.")
    if not a.prueba:
        if run("git", "status", "--porcelain").stdout.strip():
            die("hay cambios sin guardar en git. hacé commit y push antes.")
        run("git", "fetch", "origin")
        if run("git", "rev-parse", "HEAD").stdout != run("git", "rev-parse", "origin/main").stdout:
            die("el código de esta versión no está subido: hacé git push antes.")
        if run("gh", "release", "view", f"v{v}", "-R", REPO, check=False).returncode == 0:
            die(f"la versión v{v} ya está publicada. subí el número de versión.")
        if not a.notas or not a.notas.is_file():
            die("falta --notas con lo que trae la versión.")

    # firmar
    from firma_publica import PUBLICA
    if not a.clave.is_file():
        die(f"no encuentro la clave en {a.clave}.")
    secret = clave.unseal(json.loads(a.clave.read_text(encoding="utf-8")), clave.ask_password(confirm=False))
    if secret is None:
        die("contraseña incorrecta.")
    if ed25519.public_key(secret).hex() != PUBLICA:
        die("esa clave no es la que trae la app (app/firma_publica.py).")
    sha = sha256(a.instalador)
    text = signed_text(v, sha)
    sig = ed25519.sign(secret, text)
    if not ed25519.verify(bytes.fromhex(PUBLICA), text, sig):
        die("la firma no se pudo comprobar.")
    shas = {m: sha256(a.instalador.parent / m) for m in MODULOS}
    mtext = signed_mods(v, shas)
    msig = ed25519.sign(secret, mtext)
    if not ed25519.verify(bytes.fromhex(PUBLICA), mtext, msig):
        die("la firma de los módulos no se pudo comprobar.")

    out = a.prueba or (ROOT / "out" / f"publicar-{v}")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copy2(a.instalador, out / SETUP)
    (out / "SHA256.txt").write_bytes(text)
    (out / "SHA256.txt.firma").write_text(sig.hex() + "\n", encoding="utf-8", newline="\n")
    (out / "MODULOS.txt").write_bytes(mtext)
    (out / "MODULOS.txt.firma").write_text(msig.hex() + "\n", encoding="utf-8", newline="\n")
    for m in MODULOS:
        shutil.copy2(a.instalador.parent / m, out / m)
    files = [out / n for n in (SETUP, *MODULOS, "SHA256.txt", "SHA256.txt.firma", "MODULOS.txt", "MODULOS.txt.firma")]
    ff = ROOT / "out" / "fuentes-ffmpeg"
    if ff.is_dir():
        with zipfile.ZipFile(out / "fuentes-ffmpeg.zip", "w", zipfile.ZIP_STORED) as z:
            for f in sorted(ff.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(ff))
        files.append(out / "fuentes-ffmpeg.zip")
    if a.prueba:
        print(f"prueba: archivos de la versión {v} en {out} (no se publicó nada).")
        return

    # archivar
    arch = ROOT / "versiones" / v
    arch.mkdir(parents=True, exist_ok=True)
    shutil.copy2(a.instalador, arch / f"YoTengo-Setup-{v}.exe")
    for m in MODULOS:
        shutil.copy2(out / m, arch / f"{m[:-4]}-{v}.exe")
    for n in ("SHA256.txt", "SHA256.txt.firma", "MODULOS.txt", "MODULOS.txt.firma"):
        shutil.copy2(out / n, arch / n)
    src = arch / "fuentes"
    shutil.rmtree(src, ignore_errors=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in ("app", "licencias", "tools"):
        shutil.copytree(ROOT / d, src / d, ignore=ignore)
    for f in ("LEEME.txt", "LICENCIA.txt", "YoTengo.spec", "installer.iss", "modulo.txt", "cambios-congelados.md"):
        if (ROOT / f).is_file():
            shutil.copy2(ROOT / f, src / f)

    # publicar
    notes = out / "notas.md"
    notes.write_text(
        f"**Para instalar: bajá solo `{SETUP}`** (abajo, en Assets) y abrilo: es la app completa."
        " Si querés una sola parte, bajá `YoTengo-Link.exe`, `YoTengo-Sonidos.exe` o `YoTengo-Musica-libre.exe`;"
        " si ya tenés YO-Tengo, se suma a la misma app. Los demás archivos son para"
        " la verificación de la firma y las licencias.\n\n"
        + a.notas.read_text(encoding="utf-8").strip()
        + f"\n\n---\n\n**Instalar:** bajá `{SETUP}` y abrilo. Si ya tenés YO-Tengo, la app te avisa sola"
          " y se actualiza desde opciones; tu configuración y tus archivos se conservan.\n\n"
          "**SHA-256** de cada instalador:\n```\n" + "".join(f"{h}  {n}\n" for n, h in {SETUP: sha, **shas}.items()) + "```\n"
          "`SHA256.txt.firma` y `MODULOS.txt.firma` son las firmas de Ni_cO: la app las comprueba antes de instalar.\n"
          "`fuentes-ffmpeg.zip`: el código fuente de FFmpeg que acompaña la app (LGPL).\n",
        encoding="utf-8")
    run("gh", "release", "create", f"v{v}", *map(str, files), "-R", REPO, "--target", "main",
        "--title", f"YO-Tengo {v}", "--notes-file", str(notes), "--latest")
    print(f"publicada: https://github.com/{REPO}/releases/tag/v{v}")
    print(f"archivada en {arch}")


if __name__ == "__main__":
    main()
