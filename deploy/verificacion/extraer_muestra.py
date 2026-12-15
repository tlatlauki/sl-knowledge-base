"""RM-PRE-05 (T-13): descarga una muestra variada del piloto a tests/fixtures/real/.

Solo lectura: Basecamp con GET y Odoo con `search_read`. Los datos reales quedan en una
carpeta ignorada por Git; nunca se imprimen aquí. El script solo muestra conteos.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import httpx
from _comun import RAIZ, cargar_env, requerir

DESTINO = RAIZ / "tests" / "fixtures" / "real"
UA = {"User-Agent": "sl-knowledge-base (muestra fase 0)"}
# Cuántas tarjetas de cada categoría entran a la muestra. La automatización solo deja
# marcas en una parte de las tarjetas, así que se muestrea por marca y no por columna.
CUPOS = {"migrado": 9, "enlace": 3, "titulo_ref": 3, "sin_marca": 3}
MAX_TICKETS = 15
RE_TICKET_URL = re.compile(r"helpdesk\.ticket/(\d+)")
RE_REF = re.compile(r"\(#(\d{3,6})\)\s*$")
RE_MIGRADO = re.compile(r"Migrado desde Odoo Helpdesk ticket #(\d+)")


def categoria(detalle: dict[str, Any]) -> str:
    desc = detalle.get("description") or ""
    if "Migrado desde" in desc:
        return "migrado"
    if "helpdesk.ticket/" in desc:
        return "enlace"
    if RE_REF.search(detalle.get("title", "")):
        return "titulo_ref"
    return "sin_marca"


def obtener(http: httpx.Client, url: str) -> httpx.Response:
    for _ in range(5):
        r = http.get(url)
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", "5")))
            continue
        return r
    return r


def paginar(http: httpx.Client, url: str | None) -> list[dict[str, Any]]:
    filas: list[dict[str, Any]] = []
    while url:
        r = obtener(http, url)
        r.raise_for_status()
        filas.extend(r.json())
        enlace = r.links.get("next")
        url = enlace["url"] if enlace else None
    return filas


@contextmanager
def basecamp_sesion(env: dict[str, str]) -> Iterator[tuple[httpx.Client, str]]:
    """Cliente de Basecamp ya autenticado y la URL base de la cuenta."""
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
        r.raise_for_status()
        http.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        yield http, base


def elegir(tarjetas: list[dict[str, Any]], cupo: int) -> list[dict[str, Any]]:
    """Mezcla recientes y antiguas: la mitad más nuevas y el resto más viejas."""
    ordenadas = sorted(tarjetas, key=lambda t: t.get("created_at", ""))
    if len(ordenadas) <= cupo:
        return ordenadas
    viejas = cupo // 2
    nuevas = cupo - viejas
    return ordenadas[:viejas] + ordenadas[-nuevas:]


def basecamp(env: dict[str, str]) -> list[dict[str, Any]]:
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
        r.raise_for_status()
        http.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        proyecto = obtener(http, f"{base}/projects/{env['BASECAMP_PROJECT_ID']}.json").json()
        tabla = next(d for d in proyecto["dock"] if d.get("name") == "kanban_board")
        columnas = obtener(http, tabla["url"]).json()["lists"]
        por_categoria: dict[str, list[dict[str, Any]]] = {c: [] for c in CUPOS}
        for col in columnas:
            for t in paginar(http, col.get("cards_url")):
                detalle = obtener(http, t["url"]).json()
                detalle["_columna"] = col["title"].strip()
                por_categoria[categoria(detalle)].append(detalle)
        completas: list[dict[str, Any]] = []
        for nombre, cupo in CUPOS.items():
            for detalle in elegir(por_categoria[nombre], cupo):
                detalle["_categoria"] = nombre
                detalle["_comentarios"] = (
                    paginar(http, detalle["comments_url"]) if detalle.get("comments_count") else []
                )
                completas.append(detalle)
        return completas


def odoo(
    env: dict[str, str], ids: list[int], refs: list[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    base = env["ODOO_URL"].rstrip("/")
    cab = {
        "Authorization": f"bearer {env['ODOO_API_KEY']}",
        "X-Odoo-Database": env["ODOO_DB"],
        "Content-Type": "application/json",
    }
    metodos_lectura = {"search_read"}  # EX-01: solo lectura
    with httpx.Client(timeout=60) as http:

        def leer(modelo: str, cuerpo: dict[str, Any]) -> list[dict[str, Any]]:
            metodo = "search_read"
            assert metodo in metodos_lectura
            r = http.post(f"{base}/json/2/{modelo}/{metodo}", headers=cab, json=cuerpo)
            r.raise_for_status()
            return list(r.json())

        tickets = leer(
            "helpdesk.ticket",
            {"domain": ["|", ("id", "in", ids), ("ticket_ref", "in", refs)], "limit": MAX_TICKETS},
        )
        ids = [t["id"] for t in tickets]
        mensajes = leer(
            "mail.message",
            {
                "domain": [("model", "=", "helpdesk.ticket"), ("res_id", "in", ids)],
                "fields": [
                    "id",
                    "res_id",
                    "body",
                    "message_type",
                    "subtype_id",
                    "author_id",
                    "date",
                    "email_from",
                ],
                "order": "date asc",
            },
        )
        return tickets, mensajes


def main() -> int:
    env = cargar_env()
    requerir(
        env,
        "BASECAMP_ACCOUNT_ID",
        "BASECAMP_CLIENT_ID",
        "BASECAMP_CLIENT_SECRET",
        "BASECAMP_REFRESH_TOKEN",
        "BASECAMP_PROJECT_ID",
        "ODOO_URL",
        "ODOO_DB",
        "ODOO_API_KEY",
    )
    DESTINO.mkdir(parents=True, exist_ok=True)
    tarjetas = basecamp(env)
    for t in tarjetas:
        (DESTINO / f"tarjeta-{t['id']}.json").write_text(
            json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    texto = json.dumps(tarjetas, ensure_ascii=False)
    ids = sorted(
        {int(i) for i in RE_TICKET_URL.findall(texto)}
        | {int(i) for i in RE_MIGRADO.findall(texto)}
    )
    refs = sorted({m.group(1) for t in tarjetas if (m := RE_REF.search(t.get("title", "")))})
    conteo: dict[str, int] = {}
    for t in tarjetas:
        conteo[t["_categoria"]] = conteo.get(t["_categoria"], 0) + 1
    print(f"Tarjetas guardadas: {len(tarjetas)} {conteo}")
    print(f"Tickets por id: {len(ids)}; por referencia visible en el título: {len(refs)}")
    tickets, mensajes = odoo(env, ids, refs)
    for tk in tickets:
        hilo = [m for m in mensajes if m["res_id"] == tk["id"]]
        (DESTINO / f"ticket-{tk['id']}.json").write_text(
            json.dumps({"ticket": tk, "mensajes": hilo}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(f"Tickets guardados: {len(tickets)}; mensajes: {len(mensajes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
