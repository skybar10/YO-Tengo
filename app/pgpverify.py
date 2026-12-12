# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Verificación mínima de firmas OpenPGP (RSA, versión 4), sin dependencias externas.

Solo sirve para comprobar que un archivo fue firmado por una de las claves de TRUSTED,
que van fijas dentro de la app (nunca se bajan de internet)."""
import hashlib

# Clave de firma de las versiones de yt-dlp.
# Huella de la clave principal: AC0CBBE6848D6A873464AF4E57CF65933B5A7581
# Extraída de https://github.com/yt-dlp/yt-dlp/blob/master/public.key y comprobada con gpg (2026-12-05).
# key id (16 hex, minúsculas) -> (n, e, huella)
TRUSTED = {
    "57cf65933b5a7581": (int(
        "f4ac5f738c63c0b74b6196de42d5e6f371c0155fb35bd6ff9ea908e4f961197531135428375803399e002b947766fdf6"
        "6acd480efa9018ac1eb418a7a0edf7d40dff92d1714a11975e44b61e01aaaa2a14a26d56a50e3bce04ecedbb75bad3b1"
        "cb113400a80ef04cfb88b765aa9a92fad0d21ccabdbb2f1aa681d37798dbd9da22cef9b3f49ca47f0be3e013d1f8cadc"
        "b00dad76cccc7a3e66429d538e3aee97644166754c71750f5f143a9df4b701298d8b0ce712628d6c698d185a26561edc"
        "d5a19bb590ece39d2e458eaff204724b2260c7ee93711e6eecfcf9dababa66405b4316bba4b7eda58439e9294986aff2"
        "3fdc81ea1ff5fef673e84b8ba2a90e47a5b941f012bee167e96a2120ef92e7bee38f7d920f298c976bfd00ed0a233308"
        "0eac3f3ca334fe54290a92427e8a35d9ee01cd8e670169474a2bb7c320439823adcbc9ce905a41904e28057df4945d61"
        "c308ef5a5cd84fdde8ea15680632d094b2b6e4709916b9663bab9011cbfd391db48cdcae0353d7aab67c66895d5643c9"
        "d7b88f49809411be1e4f4e49f2e4bb71ab3726aaf58ef538c705baecd7804f10ef5f717c4a2ff08505bcd70d2bef0200"
        "2b76aaa53289dc43fca271395f2faab327c10a162a96d7840c4dd027e92bae653a1d5c24e2227c284fb5a38ee14f28a7"
        "6f7c7d463f86e7a9dcd39f32f10920c812d7f27cfb085fef4623b26493fcd98d"
        , 16), 65537, "ac0cbbe6848d6a873464af4e57cf65933b5a7581"),
}

_DIGEST_INFO = {
    8: (hashlib.sha256, bytes.fromhex("3031300d060960864801650304020105000420")),
    9: (hashlib.sha384, bytes.fromhex("3041300d060960864801650304020205000430")),
    10: (hashlib.sha512, bytes.fromhex("3051300d060960864801650304020305000440")),
}


def packets(data):
    """Recorre los paquetes OpenPGP binarios: devuelve (tag, cuerpo)."""
    i = 0
    while i < len(data):
        b = data[i]
        if not b & 0x80:
            raise ValueError("paquete inválido")
        if b & 0x40:                                   # formato nuevo
            tag, i = b & 0x3F, i + 1
            o1 = data[i]
            if o1 < 192:
                n, i = o1, i + 1
            elif o1 < 224:
                n, i = ((o1 - 192) << 8) + data[i + 1] + 192, i + 2
            elif o1 == 255:
                n, i = int.from_bytes(data[i + 1:i + 5], "big"), i + 5
            else:
                raise ValueError("longitud parcial no soportada")
        else:                                          # formato viejo
            tag, lt, i = (b >> 2) & 0x0F, b & 3, i + 1
            if lt == 3:
                raise ValueError("longitud indeterminada no soportada")
            size = (1, 2, 4)[lt]
            n, i = int.from_bytes(data[i:i + size], "big"), i + size
        body = data[i:i + n]
        if len(body) != n:
            raise ValueError("paquete cortado")
        yield tag, body
        i += n


def _mpi(buf, i):
    bits = int.from_bytes(buf[i:i + 2], "big")
    n = (bits + 7) // 8
    return int.from_bytes(buf[i + 2:i + 2 + n], "big"), i + 2 + n


def rsa_keys(key_bytes):
    """Claves RSA v4 (principal y subclaves) de un bloque de clave pública binario: {keyid: (n, e, huella)}."""
    out = {}
    for tag, body in packets(key_bytes):
        if tag in (6, 14) and body[0] == 4 and body[5] in (1, 3):
            n, j = _mpi(body, 6)
            e, _ = _mpi(body, j)
            fp = hashlib.sha1(b"\x99" + len(body).to_bytes(2, "big") + body).hexdigest()
            out[fp[-16:]] = (n, e, fp)
    return out


def verify(data, sig_bytes, trusted=None):
    """True solo si sig_bytes es una firma v4 RSA válida de data hecha por una clave de trusted."""
    trusted = TRUSTED if trusted is None else trusted
    try:
        for tag, body in packets(sig_bytes):
            if tag != 2 or body[0] != 4:
                continue
            sigtype, pkalgo, halgo = body[1], body[2], body[3]
            if sigtype not in (0, 1) or pkalgo not in (1, 3) or halgo not in _DIGEST_INFO:
                continue
            hlen = int.from_bytes(body[4:6], "big")
            hashed = body[6:6 + hlen]
            ulen = int.from_bytes(body[6 + hlen:8 + hlen], "big")
            unhashed = body[8 + hlen:8 + hlen + ulen]
            k = 8 + hlen + ulen
            left16 = body[k:k + 2]
            s, _ = _mpi(body, k + 2)
            issuers = set()
            for sp in (hashed, unhashed):
                j = 0
                while j < len(sp):
                    o1 = sp[j]
                    if o1 < 192:
                        ln, j = o1, j + 1
                    elif o1 < 255:
                        ln, j = ((o1 - 192) << 8) + sp[j + 1] + 192, j + 2
                    else:
                        ln, j = int.from_bytes(sp[j + 1:j + 5], "big"), j + 5
                    typ, val = sp[j] & 0x7F, sp[j + 1:j + ln]
                    if typ == 16:
                        issuers.add(val.hex())
                    elif typ == 33 and val[:1] == b"\x04":
                        issuers.add(val[1:].hex()[-16:])
                    j += ln
            msg = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n") if sigtype == 1 else data
            hfn, prefix = _DIGEST_INFO[halgo]
            h = hfn(msg + body[:6 + hlen] + b"\x04\xff" + (6 + hlen).to_bytes(4, "big")).digest()
            if h[:2] != left16:
                continue
            for kid in issuers:
                if kid not in trusted:
                    continue
                n, e = trusted[kid][:2]
                size = (n.bit_length() + 7) // 8
                t = prefix + h
                if size < len(t) + 11:
                    continue
                em = b"\x00\x01" + b"\xff" * (size - len(t) - 3) + b"\x00" + t
                if pow(s, e, n).to_bytes(size, "big") == em:
                    return True
    except Exception:
        return False
    return False
