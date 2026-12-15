"""Busca datos personales en lo que se va a distribuir, incluido lo comprimido (PYZ de PyInstaller, zips).

Uso:
  python scan_privacy.py <ruta> [<ruta> ...] -t <término> [-t <término> ...]

Revisá lo que se distribuye, no la carpeta instalada (el desinstalador guarda rutas locales que no viajan):
  dist\\YoTengo  bin  licencias  LEEME.txt  LICENCIA.txt  out\\YoTengo-Setup.exe  out\\fuentes-ffmpeg

Cada término se busca en minúsculas, mayúsculas y capitalizado, con y sin tildes,
codificado en UTF-8, UTF-16 (Windows) y Latin-1. Sale con código 1 si encuentra algo."""
import argparse
import io
import os
import sys
import tarfile
import tempfile
import unicodedata
import zipfile
from pathlib import Path

GENERIC = ["c:\\users\\", "c:/users/", "\\desktop\\", "/desktop/", "onedrive", "\\appdata\\local\\temp\\"]


def variants(term):
    base = {term, term.lower(), term.upper(), term.title()}
    plain = {"".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)) for t in base}
    return base | plain


def needles(terms):
    out = []
    for t in terms:
        for v in variants(t):
            for enc in ("utf-8", "utf-16-le", "latin-1"):
                try:
                    out.append((t, enc, v.encode(enc)))
                except UnicodeEncodeError:
                    pass
    return out


def main():
    sys.stdout.reconfigure(errors="replace")   # la consola de Windows no tiene todos los caracteres
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("-t", "--term", action="append", default=[])
    a = ap.parse_args()
    terms = a.term + GENERIC
    ndl = needles(terms)
    hits, seen = [], set()
    stats = {"archivos": 0, "internos": 0, "pyz": 0}

    def scan(name, data):
        for t, enc, n in ndl:
            i = data.find(n)
            if i >= 0 and (name, t) not in seen:
                seen.add((name, t))
                ctx = data[max(0, i - 40): i + len(n) + 60]
                hits.append((name, t, enc, ctx.decode(enc if enc != "utf-8" else "utf-8", "replace")))

    def scan_pyinstaller(name, path):
        try:
            from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader
            car = CArchiveReader(str(path))
        except Exception:
            return
        for entry in car.toc:
            data = car.extract(entry)
            if data is None:
                continue
            stats["internos"] += 1
            scan(f"{name}!{entry}", data)
            if data[:4] == b"PYZ\x00":
                fd, tmp = tempfile.mkstemp(suffix=".pyz")
                os.close(fd)
                try:
                    Path(tmp).write_bytes(data)
                    pyz = ZlibArchiveReader(tmp)
                    for mod in pyz.toc:
                        try:
                            code = pyz.extract(mod, raw=True)
                        except TypeError:
                            code = pyz.extract(mod)
                        if isinstance(code, (bytes, bytearray)):
                            stats["internos"] += 1
                            stats["pyz"] += 1
                            scan(f"{name}!PYZ!{mod}", bytes(code))
                finally:
                    os.unlink(tmp)

    def scan_file(f, label):
        data = f.read_bytes()
        stats["archivos"] += 1
        scan(label, data)
        low = f.name.lower()
        if low.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for n in z.namelist():
                        scan(f"{label}!{n}", z.read(n))
            except zipfile.BadZipFile:
                pass
        elif low.endswith((".tar.gz", ".tgz")):
            # los tar de código fuente de terceros solo se revisan por nombre de archivo y metadatos
            try:
                with tarfile.open(f) as tz:
                    for m in tz.getmembers():
                        scan(f"{label}!{m.name}", f"{m.name} {m.uname} {m.gname}".encode())
            except tarfile.TarError:
                pass
        if low.endswith(".exe") and data[:2] == b"MZ" and b"MEI\x0c\x0b\x0a\x0b\x0e" in data[-4096:]:
            scan_pyinstaller(label, f)

    for p in map(Path, a.paths):
        if p.is_file():
            scan_file(p, p.name)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    scan_file(f, f"{p.name}\\{f.relative_to(p)}")
        else:
            print(f"NO EXISTE: {p}")

    print(f"archivos: {stats['archivos']} · entradas internas: {stats['internos']} · módulos PYZ: {stats['pyz']}")
    if stats["pyz"] < 50:
        print("ATENCIÓN: se abrieron muy pocos módulos del PYZ; puede que el escáner no esté leyendo el ejecutable.")
    for name, t, enc, ctx in hits:
        print(f"[{t} · {enc}] {name}: ...{ctx!r}...")
    if hits:
        sys.exit(1)
    print("SIN COINCIDENCIAS")


if __name__ == "__main__":
    main()
