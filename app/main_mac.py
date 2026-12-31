# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""YO-Tengo para Mac: arranca la app. Todo lo propio de Mac está en plataforma_mac.py.

YOTENGO_PRUEBA=codigo|ventana|cerrar|primera corre las pruebas de prueba_mac.py en vez de la app (las usa GitHub Actions)."""
import os
import sys

if sys.platform != "darwin":
    sys.exit("main_mac.py es la versión de Mac. En Windows se usa main.py.")

import registro_mac  # noqa: E402

registro_mac.abrir()        # primero: así queda anotado hasta un error al cargar la app

import plataforma_mac  # noqa: E402

if __name__ == "__main__":
    if os.environ.get("YOTENGO_PRUEBA"):
        import prueba_mac
        sys.exit(prueba_mac.correr(os.environ["YOTENGO_PRUEBA"]))
    plataforma_mac.salir_al_cerrar()
