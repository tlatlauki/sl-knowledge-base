"""RM-PRE-08 (parcial): DNS y puertos del VPS.

SSH por llave, Docker y el snapshot se confirman a mano en el servidor.
"""

from __future__ import annotations

import socket
import sys

from _comun import Informe

DOMINIOS = ["kb.dariomorales.com.mx", "chat.dariomorales.com.mx"]
PUERTOS = [22, 80, 443]


def main() -> int:
    informe = Informe("vps", [])
    ok = True
    ips: set[str] = set()
    for dominio in DOMINIOS:
        try:
            ip = socket.gethostbyname(dominio)
            ips.add(ip)
            informe.linea(f"[OK] {dominio} -> {ip}")
        except socket.gaierror:
            informe.linea(f"[FALLA] {dominio} no resuelve")
            ok = False
    if len(ips) == 1:
        ip = next(iter(ips))
        informe.linea(f"[OK] ambos dominios apuntan a la misma IP: {ip}")
        for puerto in PUERTOS:
            try:
                with socket.create_connection((ip, puerto), timeout=5):
                    informe.linea(f"[OK] puerto {puerto} abierto")
            except OSError:
                informe.linea(f"[AVISO] puerto {puerto} cerrado o filtrado")
    elif len(ips) > 1:
        informe.linea("[FALLA] los dominios apuntan a IP distintas")
        ok = False
    informe.guardar()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
