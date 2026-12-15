"""RM-PRE-01: lectura de tickets OK y escritura rechazada (RNF-02).

La prueba de escritura apunta a un id inexistente, así que no puede modificar datos:
si la clave tuviera permiso de escritura, Odoo respondería "registro no existe" en
lugar de "acceso denegado", y el script lo marca como fallo.
"""

from __future__ import annotations

import sys

import httpx
from _comun import Informe, cargar_env, requerir


def main() -> int:
    env = cargar_env()
    requerir(env, "ODOO_URL", "ODOO_DB", "ODOO_API_KEY")
    informe = Informe("odoo", [env["ODOO_API_KEY"]])
    base = env["ODOO_URL"].rstrip("/")
    cabeceras = {
        "Authorization": f"bearer {env['ODOO_API_KEY']}",
        "X-Odoo-Database": env["ODOO_DB"],
        "Content-Type": "application/json",
    }
    ok = True
    with httpx.Client(timeout=30) as http:
        r = http.post(
            f"{base}/json/2/helpdesk.ticket/search_read",
            headers=cabeceras,
            json={"domain": [], "fields": ["id", "name"], "limit": 5},
        )
        lectura = r.status_code == 200 and isinstance(r.json(), list) and len(r.json()) > 0
        informe.linea(f"[{'OK' if lectura else 'FALLA'}] search_read helpdesk.ticket: HTTP {r.status_code}")
        if lectura:
            informe.linea(f"      tickets devueltos: {len(r.json())}")
        ok &= lectura

        # has_access no modifica nada: pregunta si el usuario podría escribir.
        ids = [t["id"] for t in r.json()][:1] if lectura else []
        r = http.post(
            f"{base}/json/2/helpdesk.ticket/has_access",
            headers=cabeceras,
            json={"ids": ids, "operation": "write"},
        )
        puede_escribir = r.status_code == 200 and r.json() is True
        informe.linea(f"      has_access(write) sobre helpdesk.ticket: HTTP {r.status_code} -> {r.text[:80]}")
        rechazada = r.status_code == 200 and r.json() is False
        informe.linea(
            f"[{'OK' if rechazada else 'FALLA'}] escritura no permitida (RNF-02)"
        )
        if puede_escribir:
            informe.linea("      La clave tiene permiso de escritura. Revisar el usuario técnico.")
        ok &= rechazada
    informe.guardar()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
