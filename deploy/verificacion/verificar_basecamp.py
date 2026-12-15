"""RM-PRE-02: renueva el token y lee columnas y tarjetas del proyecto piloto."""

from __future__ import annotations

import sys

import httpx
from _comun import Informe, cargar_env, requerir

UA = {"User-Agent": "sl-knowledge-base (verificacion fase 0)"}


def main() -> int:
    env = cargar_env()
    requerir(
        env,
        "BASECAMP_ACCOUNT_ID",
        "BASECAMP_CLIENT_ID",
        "BASECAMP_CLIENT_SECRET",
        "BASECAMP_REFRESH_TOKEN",
        "BASECAMP_PROJECT_ID",
    )
    informe = Informe(
        "basecamp",
        [env["BASECAMP_CLIENT_SECRET"], env["BASECAMP_REFRESH_TOKEN"]],
    )
    base = f"https://3.basecampapi.com/{env['BASECAMP_ACCOUNT_ID']}"
    with httpx.Client(timeout=30, headers=UA) as http:
        r = http.post(
            "https://launchpad.37signals.com/authorization/token",
            params={
                "type": "refresh",
                "client_id": env["BASECAMP_CLIENT_ID"],
                "client_secret": env["BASECAMP_CLIENT_SECRET"],
                "refresh_token": env["BASECAMP_REFRESH_TOKEN"],
            },
        )
        if r.status_code != 200 or "access_token" not in r.json():
            informe.linea(f"[FALLA] renovación del token: HTTP {r.status_code}")
            informe.guardar()
            return 1
        token = r.json()["access_token"]
        informe.secretos.append(token)
        informe.linea("[OK] token renovado")
        http.headers["Authorization"] = f"Bearer {token}"

        r = http.get(f"{base}/projects/{env['BASECAMP_PROJECT_ID']}.json")
        if r.status_code != 200:
            informe.linea(f"[FALLA] lectura del proyecto: HTTP {r.status_code}")
            lista = http.get(f"{base}/projects.json")
            if lista.status_code == 200:
                informe.linea("      Proyectos visibles para la cuenta técnica (id: nombre):")
                for p in lista.json():
                    informe.linea(f"      {p.get('id')}: {p.get('name')}")
            else:
                informe.linea(f"      listado de proyectos: HTTP {lista.status_code}")
            informe.guardar()
            return 1
        proyecto = r.json()
        informe.linea(f"[OK] proyecto: {proyecto.get('name')}")
        tabla = next(
            (d for d in proyecto.get("dock", []) if d.get("name") == "kanban_board"), None
        )
        if not tabla:
            informe.linea("[FALLA] el proyecto no tiene tabla de tarjetas")
            informe.guardar()
            return 1

        r = http.get(tabla["url"])
        columnas = r.json().get("lists", []) if r.status_code == 200 else []
        informe.linea(f"[{'OK' if columnas else 'FALLA'}] columnas: {len(columnas)}")
        total = 0
        for col in columnas:
            tarjetas = 0
            url: str | None = col.get("cards_url")
            while url:
                pag = http.get(url)
                if pag.status_code != 200:
                    break
                tarjetas += len(pag.json())
                enlace = pag.links.get("next")
                url = enlace["url"] if enlace else None
            total += tarjetas
            informe.linea(f"      {col.get('title')}: {tarjetas} tarjetas")
        informe.linea(f"[{'OK' if total else 'FALLA'}] tarjetas totales: {total}")
        informe.guardar()
        return 0 if columnas and total else 1


if __name__ == "__main__":
    sys.exit(main())
