# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Crea la clave con la que se firman las versiones de YO-Tengo. Se usa UNA sola vez.

Uso (en una terminal, desde la carpeta del proyecto):
  python tools\\clave.py

- Pide una contraseña (dos veces). Sin ella, la clave no sirve.
- Guarda la clave privada cifrada FUERA del repositorio:
      %USERPROFILE%\\YoTengo-clave\\yotengo-firma.clave
  Hacé una copia en un pendrive y anotá la contraseña en un lugar seguro.
  Nunca la subas a GitHub ni la mandes por mail.
- Para comprobar que te acordás la contraseña:  python tools\\clave.py --probar
- Escribe la parte pública en app\\firma_publica.py: esa sí va al repositorio y dentro de la app.

Si perdés la clave o la contraseña, las apps instaladas no aceptan más actualizaciones:
habría que publicar una versión con una clave nueva y que cada persona la baje a mano una vez."""
import argparse
import getpass
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import ed25519  # noqa: E402

KEY_FILE = Path(os.environ.get("USERPROFILE") or Path.home()) / "YoTengo-clave" / "yotengo-firma.clave"
PUB_FILE = ROOT / "app" / "firma_publica.py"
N, R, P = 2 ** 17, 8, 1          # scrypt: unos 128 MB y un segundo por intento


def _derive(password, salt, n=N, r=R, p=P):
    k = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=256 << 20, dklen=64)
    return k[:32], k[32:]


def seal(secret, password):
    salt = os.urandom(16)
    k_enc, k_mac = _derive(password, salt)
    ct = bytes(a ^ b for a, b in zip(secret, k_enc))       # 32 bytes, clave de un solo uso por sal
    mac = hmac.new(k_mac, salt + ct, hashlib.sha256).digest()
    return {"formato": "yotengo-firma-1", "kdf": "scrypt", "n": N, "r": R, "p": P,
            "sal": salt.hex(), "cifrada": ct.hex(), "mac": mac.hex(), "publica": ed25519.public_key(secret).hex()}


def unseal(data, password):
    """Devuelve la clave privada, o None si la contraseña no es la correcta."""
    salt, ct = bytes.fromhex(data["sal"]), bytes.fromhex(data["cifrada"])
    k_enc, k_mac = _derive(password, salt, data["n"], data["r"], data["p"])
    if not hmac.compare_digest(hmac.new(k_mac, salt + ct, hashlib.sha256).digest(), bytes.fromhex(data["mac"])):
        return None
    secret = bytes(a ^ b for a, b in zip(ct, k_enc))
    return secret if ed25519.public_key(secret).hex() == data["publica"] else None


def ask_password(confirm):
    pw = os.environ.get("YOTENGO_CLAVE_PASS")                # solo para pruebas automáticas
    if pw:
        return pw
    pw = getpass.getpass("contraseña de la clave: ")
    if confirm:
        if len(pw) < 10:
            sys.exit("la contraseña tiene que tener al menos 10 caracteres.")
        if getpass.getpass("repetila: ") != pw:
            sys.exit("no coinciden. no se creó nada.")
    return pw


def write_public(pub_hex, path=PUB_FILE):
    path.write_text(
        "# SPDX-FileCopyrightText: 2026 Ni_cO\n# SPDX-License-Identifier: GPL-3.0-only\n"
        '"""Clave pública de Ni_cO: la app solo instala actualizaciones firmadas con su pareja privada.\n'
        'La escribe tools/clave.py; no la cambies a mano."""\n'
        f'PUBLICA = "{pub_hex}"\n', encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description="crea la clave de firma de YO-Tengo (una sola vez)")
    ap.add_argument("--clave", type=Path, default=KEY_FILE, help="dónde guardar la clave privada")
    ap.add_argument("--publica", type=Path, default=PUB_FILE, help="dónde escribir la clave pública")
    ap.add_argument("--probar", action="store_true", help="solo comprobar que te acordás la contraseña")
    a = ap.parse_args()
    if a.probar:
        if not a.clave.exists():
            sys.exit(f"no hay ninguna clave en {a.clave}.")
        ok = unseal(json.loads(a.clave.read_text(encoding="utf-8")), ask_password(confirm=False))
        print("contraseña correcta." if ok else "esa no es la contraseña.")
        return
    if a.clave.exists():
        sys.exit(f"ya existe una clave en {a.clave}. no la piso: si de verdad querés otra, movela antes.")
    if ROOT in a.clave.resolve().parents:
        sys.exit("la clave privada no puede quedar dentro de la carpeta del proyecto.")
    data = seal(os.urandom(32), ask_password(confirm=True))
    a.clave.parent.mkdir(parents=True, exist_ok=True)
    a.clave.write_text(json.dumps(data, indent=1), encoding="utf-8")
    write_public(data["publica"], a.publica)
    print(f"clave privada: {a.clave}")
    print(f"clave pública: {a.publica}")
    print("ahora: copiá la clave privada a un pendrive y guardá la contraseña en un lugar seguro.")


if __name__ == "__main__":
    main()
