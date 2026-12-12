# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Biblioteca de YO-Tengo: lo que tenés en la compu, ordenado solo.

Carpeta YO-Tengo (la elige quien usa la app):
    Música\\<artista>\\<disco>\\<tema>.<ext>
    Sonidos\\<tipo>\\<sonido>.<ext>
    Link\\<lo que bajaste por link>

El índice (biblioteca.json, junto a config.json) recuerda de dónde salió cada archivo (para saber qué ya tenés
aunque lo muevas) y sus datos. Los archivos de la carpeta YO-Tengo son los únicos que la app escribe, muda o
etiqueta; las carpetas viejas (de la 1.8) solo se leen.
"""
import json
import os
import re
import shutil
import threading
import time
import urllib.parse
import uuid
from pathlib import Path

MUSIC, SOUNDS, LINK = "Música", "Sonidos", "Link"
NO_ARTIST, NO_ALBUM, NO_TYPE = "sin artista", "sin disco", "sin clasificar"
LINK_ARTIST = "link"
LIB_EXT = {"mp3", "wav", "flac", "ogg", "m4a", "aiff", "aif", "opus"}
ADD_EXT = {"mp3", "wav", "flac", "ogg", "m4a", "aiff", "aif"}
TAG_FMT = {"mp3": "mp3", "flac": "flac", "ogg": "ogg", "opus": "ogg", "m4a": "ipod"}   # wav y aiff: solo en la app
S_TYPES = ["impactos", "ambientes", "whoosh", "foley", "interfaz", "naturaleza", "voces", "notas sueltas", "loops"]
MAX_FILES = 20000
SEG = 60                         # largo máximo de cada nombre de carpeta o archivo
PATH_MAX = 240                   # Windows corta en 260
HOSTS = "yotengo.example"        # lib0.yotengo.example, lib1…: se sirven solo dentro de la ventana, no en la red

# Palabras para adivinar el tipo de un sonido por su nombre, sus etiquetas o su carpeta (inglés y castellano).
TYPE_WORDS = {
    "loops": ["loop", "loops", "bpm", "looped"],
    "whoosh": ["whoosh", "woosh", "swoosh", "swish", "swipe", "swoop", "passby", "flyby", "zas"],
    "impactos": ["impact", "impacts", "hit", "hits", "punch", "slam", "thud", "crash", "bang", "boom", "smash", "knock",
                 "golpe", "golpes", "impacto", "impactos", "choque", "explosion", "explosión"],
    "interfaz": ["ui", "interface", "click", "clicks", "button", "beep", "notification", "menu", "blip", "alert",
                 "boton", "botón", "notificacion", "notificación"],
    "voces": ["voice", "voices", "vocal", "vocals", "speech", "shout", "scream", "laugh", "breath", "whisper",
              "voz", "voces", "grito", "risa", "susurro"],
    "naturaleza": ["nature", "bird", "birds", "wind", "water", "rain", "river", "forest", "ocean", "sea", "thunder",
                   "insects", "waves", "lluvia", "viento", "agua", "pajaro", "pájaro", "pajaros", "pájaros", "rio",
                   "río", "mar", "bosque", "trueno", "olas"],
    "ambientes": ["ambience", "ambiance", "ambient", "atmosphere", "atmos", "roomtone", "background", "ambiente",
                  "ambientes", "atmosfera", "atmósfera"],
    "foley": ["foley", "footstep", "footsteps", "steps", "cloth", "door", "paper", "glass", "keys", "pasos",
              "puerta", "papel", "vidrio", "llaves", "ropa"],
    "notas sueltas": ["oneshot", "one-shot", "note", "stab", "nota"],
}
WIN_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def seg(s, fallback, limit=SEG):
    """Un nombre que sirve como carpeta o archivo en Windows (sin caracteres prohibidos ni puntos al final)."""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f‪-‮⁦-⁩]', " ", str(s or ""))
    s = " ".join(s.split()).strip(" .")[:limit].strip(" .")
    if not s:
        return fallback
    return "_" + s if s.split(".")[0].lower() in WIN_RESERVED else s


def clean(v, limit=200):
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(v or "")).strip()[:limit]


def guess_type(*texts):
    """Tipo de sonido por palabras sueltas del nombre (lo que no se reconoce queda sin clasificar)."""
    words = set()
    for t in texts:
        low = str(t or "").lower()
        words.update(w for w in re.split(r"[^0-9a-záéíóúñü-]+", low) if w)
        words.update(w for w in re.split(r"[^0-9a-záéíóúñü]+", low) if w)
    for kind, keys in TYPE_WORDS.items():
        if any(k in words for k in keys):
            return kind
    return ""


def unique_path(folder, stem, ext):
    p = folder / f"{stem}.{ext}"
    k = 2
    while p.exists():
        p = folder / f"{stem} ({k}).{ext}"
        k += 1
    return p


def same_path(a, b):
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except Exception:
        return False


def inside(p, root):
    """¿p está adentro de root (o es root)? Sin distinguir mayúsculas, como Windows."""
    try:
        a, r = os.path.normcase(os.path.abspath(p)), os.path.normcase(os.path.abspath(root)).rstrip("\\/")
        return a == r or a.startswith(r + os.sep)
    except Exception:
        return False


class Library:
    def __init__(self, index_file, probe, retag):
        """probe(path) -> {title, artist, album, genre, dur} ; retag(path, ext, tags) -> bool (lo hace ffmpeg)."""
        self.file = Path(index_file)
        self.probe = probe
        self.retag = retag
        self.lock = threading.RLock()
        self.items = {}          # id -> datos
        self.base = None         # carpeta YO-Tengo
        self.extra = []          # carpetas viejas: [(ruta, "music" | "snd")], solo lectura
        self.scanning = False
        self._scan_again = False
        self.on_change = None    # se avisa a la ventana cuando termina un escaneo
        self._load()

    # -- índice
    def _load(self):
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
            for x in d.get("items") or []:
                if isinstance(x, dict) and isinstance(x.get("id"), str) and isinstance(x.get("path"), str):
                    self.items[x["id"]] = x
        except Exception:
            pass

    def save(self):
        with self.lock:
            data = json.dumps({"v": 1, "items": list(self.items.values())}, ensure_ascii=False)
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(data, encoding="utf-8")
            os.replace(tmp, self.file)
        except Exception:
            pass

    def roots(self):
        """Carpetas de la biblioteca: la carpeta YO-Tengo primero y después las viejas."""
        out = [self.base] if self.base else []
        return out + [Path(p) for p, _ in self.extra]

    def host_of(self, path):
        """Dirección para escucharlo dentro de la ventana (la carpeta se sirve sin pasar por la red)."""
        for i, r in enumerate(self.roots()):
            if inside(path, r):
                rel = Path(os.path.abspath(path)).relative_to(Path(os.path.abspath(r)))
                return f"https://lib{i}.{HOSTS}/" + "/".join(urllib.parse.quote(p) for p in rel.parts)
        return None

    def in_base(self, path):
        return bool(self.base) and inside(path, self.base)

    # -- rutas
    def _dir_ci(self, parent, name):
        """Reusa la carpeta que ya existe aunque cambien mayúsculas (Windows no las distingue)."""
        try:
            for d in parent.iterdir():
                if d.is_dir() and d.name.lower() == name.lower():
                    return d
        except OSError:
            pass
        return parent / name

    def plan(self, kind, ext, title, artist="", album="", stype="", link=False):
        """Dónde va un archivo dentro de la carpeta YO-Tengo (crea las carpetas)."""
        if not self.base:
            raise OSError("sin carpeta")
        if link:
            folder = self.base / LINK
        elif kind == "snd":
            folder = self._dir_ci(self.base / SOUNDS, seg(stype if stype in S_TYPES else "", NO_TYPE))
        else:
            folder = self._dir_ci(self.base / MUSIC, seg(artist, NO_ARTIST))
            folder = self._dir_ci(folder, seg(album, NO_ALBUM))
        room = PATH_MAX - len(str(folder)) - len(ext) - 8
        if room < 12:                                    # carpeta muy larga: nombres más cortos
            if kind == "music" and not link:
                folder = self._dir_ci(self._dir_ci(self.base / MUSIC, seg(artist, NO_ARTIST, 24)), seg(album, NO_ALBUM, 24))
            room = max(12, PATH_MAX - len(str(folder)) - len(ext) - 8)
        folder.mkdir(parents=True, exist_ok=True)
        return unique_path(folder, seg(title, "audio", min(SEG, room)), ext)

    def planned_exists(self, title, artist, album, exts):
        """¿Ya está ese tema donde lo dejaría la app? (lo que se ordenó desde la 1.8 no tiene su origen)."""
        if not self.base:
            return False
        folder = self._dir_ci(self._dir_ci(self.base / MUSIC, seg(artist, NO_ARTIST)), seg(album, NO_ALBUM))
        stem = seg(title, "audio")
        return any((folder / f"{stem}.{e}").is_file() for e in exts)

    # -- consultas
    def by_src(self, src):
        with self.lock:
            for x in self.items.values():
                if x.get("src") == src and os.path.isfile(x["path"]):
                    return x
        return None

    def get(self, iid):
        with self.lock:
            x = self.items.get(str(iid or ""))
            return dict(x) if x else None

    def listing(self, kind):
        with self.lock:
            xs = [dict(x) for x in self.items.values() if x.get("kind") == kind]
        out = []
        for x in xs:
            url = self.host_of(x["path"])
            if not url:
                continue
            src = x.get("src") or ""
            out.append({"id": x["id"], "title": x.get("title") or "", "artist": x.get("artist") or "",
                        "album": x.get("album") or "", "genre": x.get("genre") or "", "type": x.get("type") or "",
                        "dur": x.get("dur") or 0, "url": url, "mine": self.in_base(x["path"]),
                        "link": bool(x.get("link")), "own": bool(x.get("own")), "added": x.get("added") or 0,
                        "ia": src[3:].split("/", 1)[0] if src.startswith("ia:") else "",
                        "fs": src[3:] if src.startswith("fs:") else "", "ext": Path(x["path"]).suffix.lstrip(".").lower()})
        return out

    # -- altas
    def add(self, path, kind, meta, keep_id=None):
        """Suma (o pone al día) un archivo al índice. meta: title, artist, album, genre, type, dur, src, own, link."""
        path = os.path.abspath(path)
        try:
            st = os.stat(path)
        except OSError:
            return None
        with self.lock:
            # al editar, el archivo puede haberse mudado: lo de antes se busca por su número, no por la ruta nueva
            old = self.items.get(keep_id) if keep_id else None
            old = old or next((x for x in self.items.values() if same_path(x["path"], path)), None)
            iid = keep_id or (old["id"] if old else uuid.uuid4().hex[:12])
            x = dict(old or {}, id=iid, path=path, size=st.st_size, mtime=int(st.st_mtime), kind=kind,
                     added=(old or {}).get("added") or int(time.time()))
            for k in ("title", "artist", "album", "genre", "type", "src", "lic"):
                if k in meta:
                    x[k] = clean(meta[k])
            for k in ("own", "link"):
                if k in meta:
                    x[k] = bool(meta[k])
            if meta.get("dur"):
                x["dur"] = round(float(meta["dur"]), 1)
            self.items[iid] = x
        return iid

    def remove_path(self, path):
        with self.lock:
            for k in [k for k, x in self.items.items() if same_path(x["path"], path)]:
                del self.items[k]

    # -- escaneo de las carpetas (en segundo plano)
    def scan(self):
        with self.lock:
            if self.scanning:
                self._scan_again = True
                return
            self.scanning = True
        threading.Thread(target=self._scan, daemon=True).start()

    def _walk(self, root, skip=None):
        n = 0
        for dirpath, dirs, files in os.walk(root):
            if skip and inside(dirpath, skip):
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                ext = f.rsplit(".", 1)[-1].lower() if "." in f else ""
                if ext in LIB_EXT:
                    yield os.path.join(dirpath, f)
                    n += 1
                    if n >= MAX_FILES:
                        return

    def _scan(self):
        try:
            while True:
                self._scan_once()
                with self.lock:
                    if not self._scan_again:
                        break
                    self._scan_again = False
        finally:
            with self.lock:
                self.scanning = False
            self.save()
            if self.on_change:
                try:
                    self.on_change()
                except Exception:
                    pass

    def _scan_once(self):
        seen = set()
        jobs = []
        if self.base and self.base.is_dir():
            for sub, kind in ((MUSIC, "music"), (SOUNDS, "snd"), (LINK, "music")):
                r = self.base / sub
                if r.is_dir():
                    jobs += [(p, kind, "base", sub) for p in self._walk(r)]
        for p, kind in self.extra:
            if Path(p).is_dir():
                jobs += [(f, kind, "old", None) for f in self._walk(p, skip=self.base)]
        with self.lock:
            known = {os.path.normcase(x["path"]): x for x in self.items.values()}
        for path, kind, where, sub in jobs[:MAX_FILES]:
            key = os.path.normcase(os.path.abspath(path))
            if key in seen:
                continue
            seen.add(key)
            try:
                st = os.stat(path)
            except OSError:
                continue
            old = known.get(key)
            fresh = old and old.get("size") == st.st_size and old.get("mtime") == int(st.st_mtime)
            meta = {}
            if not fresh:
                info = self.probe(path) or {}
                meta = {"title": info.get("title") or Path(path).stem, "artist": info.get("artist") or "",
                        "album": info.get("album") or "", "genre": info.get("genre") or "", "dur": info.get("dur") or 0}
                if kind == "snd":
                    meta["type"] = ""
            elif old:
                meta = {"title": old.get("title"), "artist": old.get("artist"), "album": old.get("album")}
            # en la carpeta YO-Tengo, la carpeta manda (si se mueve a mano en el explorador, la biblioteca le hace caso)
            if where == "base":
                rel = Path(path).relative_to(self.base / sub).parts
                if sub == MUSIC:
                    # la carpeta manda, pero si la etiqueta es el mismo nombre (con un punto o una barra que Windows
                    # no deja en carpetas), se usa la etiqueta
                    same = lambda tagv, folder: tagv and seg(tagv, "").lower() == folder.lower()
                    a, b = meta.get("artist") or "", meta.get("album") or ""
                    meta["artist"] = (a if same(a, rel[0]) else rel[0]) if len(rel) >= 2 else (a or NO_ARTIST)
                    meta["album"] = (b if same(b, rel[1]) else rel[1]) if len(rel) >= 3 else (b or NO_ALBUM)
                    if meta["artist"] == NO_ARTIST:
                        meta["artist"] = ""
                    if meta["album"] == NO_ALBUM:
                        meta["album"] = ""
                elif sub == SOUNDS:
                    meta["type"] = rel[0] if len(rel) >= 2 and rel[0] in S_TYPES else ""
                else:
                    meta["link"] = True
            elif kind == "snd" and not fresh:
                g = (meta.get("genre") or "").lower()
                meta["type"] = g if g in S_TYPES else guess_type(Path(path).stem, Path(path).parent.name)
            self.add(path, kind, meta, keep_id=old["id"] if old else None)
        with self.lock:
            for k in [k for k, x in self.items.items() if os.path.normcase(os.path.abspath(x["path"])) not in seen]:
                del self.items[k]

    # -- cambios (artista, disco, género, tipo): etiquetas y mudanza, solo dentro de la carpeta YO-Tengo
    def edit(self, iid, data):
        """Devuelve "ok", "en uso" o "error". Afuera de la carpeta YO-Tengo solo cambia lo que muestra la app."""
        x = self.get(iid)
        if not x or not os.path.isfile(x["path"]):
            return "error"
        new = {k: clean(data[k], 120) for k in ("artist", "album", "genre", "type", "title") if k in data}
        if "type" in new and new["type"] not in S_TYPES:
            new["type"] = ""
        to_link = data.get("link") is True and x["kind"] == "music" and not x.get("artist")
        merged = dict(x, **new)
        if to_link:                       # "es de link": va a la carpeta Link
            merged["link"] = True
        path = x["path"]
        if not self.in_base(path):
            self.add(path, x["kind"], new, keep_id=iid)
            self.save()
            return "ok"
        ext = Path(path).suffix.lstrip(".").lower()
        try:
            if ext in TAG_FMT:
                tags = {"title": merged.get("title"), "artist": merged.get("artist"), "album": merged.get("album"),
                        "genre": merged.get("type") if x["kind"] == "snd" else merged.get("genre")}
                if not self.retag(path, ext, tags):
                    return "en uso" if self._locked(path) else "error"
            dest = self._where(merged, path)
            if dest and not same_path(dest, path):
                os.replace(path, dest)
                self._tidy(Path(path).parent)
                path = str(dest)
        except PermissionError:
            return "en uso"
        except OSError:
            return "error"
        new["link"] = to_link or (bool(x.get("link")) and "artist" not in new)
        self.add(path, x["kind"], new, keep_id=iid)
        self.save()
        return "ok"

    @staticmethod
    def _locked(path):
        try:
            with open(path, "r+b"):
                return False
        except OSError:
            return True

    def _where(self, x, path):
        """Carpeta que le corresponde según sus datos; None si ya está bien."""
        ext = Path(path).suffix.lstrip(".").lower()
        cur = Path(path).parent
        if x["kind"] == "snd":
            want = self.base / SOUNDS / seg(x.get("type") if x.get("type") in S_TYPES else "", NO_TYPE)
        elif x.get("link") and not x.get("artist"):
            want = self.base / LINK
        else:
            want = self.base / MUSIC / seg(x.get("artist"), NO_ARTIST) / seg(x.get("album"), NO_ALBUM)
        if os.path.normcase(str(cur)) == os.path.normcase(str(want)):
            return None
        if x["kind"] == "snd":
            target = self._dir_ci(self.base / SOUNDS, want.name)
        elif want == self.base / LINK:
            target = want
        else:
            target = self._dir_ci(self._dir_ci(self.base / MUSIC, want.parent.name), want.name)
        target.mkdir(parents=True, exist_ok=True)
        return unique_path(target, Path(path).stem, ext)

    def _tidy(self, folder):
        """Borra las carpetas que quedaron vacías (solo adentro de Música y Sonidos)."""
        for top in (self.base / MUSIC, self.base / SOUNDS):
            f = Path(folder)
            while inside(f, top) and not same_path(f, top):
                try:
                    f.rmdir()
                except OSError:
                    break
                f = f.parent

    # -- traer archivos (sumar o mudar lo viejo)
    def bring(self, src, kind, mode, own=True):
        """Copia o mueve un archivo a su lugar en la carpeta YO-Tengo y lo suma al índice. -> (id, destino)."""
        info = self.probe(src) or {}
        ext = Path(src).suffix.lstrip(".").lower()
        title = info.get("title") or Path(src).stem
        if kind == "snd":
            g = (info.get("genre") or "").lower()
            stype = g if g in S_TYPES else guess_type(Path(src).stem, Path(src).parent.name)
            dest = self.plan("snd", ext, Path(src).stem, stype=stype)
            meta = {"title": Path(src).stem, "type": stype, "dur": info.get("dur") or 0, "own": own}
        else:
            artist, album = info.get("artist") or "", info.get("album") or ""
            dest = self.plan("music", ext, title, artist, album)
            meta = {"title": title, "artist": artist, "album": album, "genre": info.get("genre") or "",
                    "dur": info.get("dur") or 0, "own": own}
        if mode == "move":
            shutil.move(src, dest)
        else:
            shutil.copy2(src, dest)
        if kind == "snd" and meta["type"] and ext in TAG_FMT:
            self.retag(str(dest), ext, {"genre": meta["type"]})
        return self.add(dest, kind, meta), dest
