"""RM-PRE-05 (T-15): estadísticas del piloto para saber qué tan representativa es la muestra.

Descarga TODAS las tarjetas del proyecto piloto y los tickets que enlazan, los guarda en
`tests/fixtures/real/completo/` (ignorado por Git) y muestra solo conteos agregados.
Solo lectura (GET en Basecamp, `search_read` y `search_count` en Odoo; EX-01).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from _comun import RAIZ, cargar_env
from extraer_muestra import (
    RE_MIGRADO,
    RE_REF,
    RE_TICKET_URL,
    basecamp_sesion,
    obtener,
    paginar,
)

DESTINO = RAIZ / "tests" / "fixtures" / "real" / "completo"
ETIQUETAS = [
    "Migrado desde",
    "Cliente",
    "Prioridad",
    "Responsable",
    "Fecha límite",
    "Descripción",
    "Detalle",
    "Antecedentes en Odoo",
    "Enlace",
    "Análisis",
    "Ejecución",
    "Seguimiento",
]
RE_ANTEC = re.compile(r"Antecedentes en Odoo[^#]*((?:#\d+[\s,y]*)+)")


def texto(html: str) -> str:
    html = re.sub(r"<br\s*/?>|</div>|</p>|</li>", "\n", html or "")
    return re.sub(r"<[^>]+>", "", html)


def main() -> int:
    env = cargar_env()
    DESTINO.mkdir(parents=True, exist_ok=True)
    corte = (datetime.now(UTC) - timedelta(days=92)).isoformat()
    with basecamp_sesion(env) as (http, base):
        proyecto = obtener(http, f"{base}/projects/{env['BASECAMP_PROJECT_ID']}.json").json()
        tabla = next(d for d in proyecto["dock"] if d.get("name") == "kanban_board")
        columnas = obtener(http, tabla["url"]).json()["lists"]
        tarjetas: list[dict[str, Any]] = []
        for col in columnas:
            for t in paginar(http, col.get("cards_url")):
                d = obtener(http, t["url"]).json()
                d["_columna"] = col["title"].strip()
                d["_comentarios"] = (
                    paginar(http, d["comments_url"]) if d.get("comments_count") else []
                )
                tarjetas.append(d)
    for t in tarjetas:
        (DESTINO / f"tarjeta-{t['id']}.json").write_text(
            json.dumps(t, ensure_ascii=False), encoding="utf-8"
        )

    def resumen(grupo: list[dict[str, Any]], nombre: str) -> None:
        n = len(grupo)
        c: Counter[str] = Counter()
        for t in grupo:
            d = t.get("description") or ""
            tx = texto(d)
            todo = json.dumps(t, ensure_ascii=False)
            c["titulo_ref"] += bool(RE_REF.search(t["title"]))
            c["migrado"] += "Migrado desde" in tx
            c["url_ticket"] += "helpdesk.ticket/" in todo
            c["bc-reply"] += "[bc-reply]" in todo
            c["con_subtareas"] += bool(t.get("steps"))
            c["con_comentarios"] += bool(t["_comentarios"])
            c["sin_ninguna_marca"] += not (
                RE_REF.search(t["title"]) or "Migrado desde" in tx or "helpdesk.ticket/" in todo
            )
            nombres = {s["title"].strip() for s in t.get("steps") or []}
            for k in ("Análisis", "Ejecución", "Seguimiento"):
                c["subtarea " + k] += k in nombres
            for k in ETIQUETAS:
                c["etiqueta " + k] += k in tx
            c["antecedentes_con_ids"] += bool(RE_ANTEC.search(tx))
        print(f"\n== {nombre}: {n} tarjetas")
        for k, v in sorted(c.items()):
            print(f"   {k}: {v} ({100 * v // max(n, 1)} %)")

    resumen(tarjetas, "TODAS")
    recientes = [t for t in tarjetas if t["created_at"] >= corte[:10]]
    resumen(recientes, "ÚLTIMOS 3 MESES (creadas)")
    por_mes = Counter(t["created_at"][:7] for t in tarjetas)
    print("\nTarjetas por mes de creación:", dict(sorted(por_mes.items())))
    print("Por columna (3 meses):", dict(Counter(t["_columna"] for t in recientes)))

    # Tickets enlazados por las tarjetas recientes
    texto_rec = json.dumps(recientes, ensure_ascii=False)
    ids = sorted({int(i) for i in RE_TICKET_URL.findall(texto_rec)} | {
        int(i) for i in RE_MIGRADO.findall(texto_rec)
    })
    refs = sorted({m.group(1) for t in recientes if (m := RE_REF.search(t["title"]))})
    base_odoo = env["ODOO_URL"].rstrip("/")
    cab = {
        "Authorization": f"bearer {env['ODOO_API_KEY']}",
        "X-Odoo-Database": env["ODOO_DB"],
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=90) as odoo:

        def sr(modelo: str, cuerpo: dict[str, Any]) -> list[dict[str, Any]]:
            r = odoo.post(f"{base_odoo}/json/2/{modelo}/search_read", headers=cab, json=cuerpo)
            r.raise_for_status()
            return list(r.json())

        tickets = sr(
            "helpdesk.ticket",
            {"domain": ["|", ("id", "in", ids), ("ticket_ref", "in", refs)]},
        )
        r = odoo.post(
            f"{base_odoo}/json/2/helpdesk.ticket/search_count",
            headers=cab,
            json={"domain": [("create_date", ">=", corte[:10])]},
        )
        total_3m = r.json() if r.status_code == 200 else "n/d"
        encontrados_id = {t["id"] for t in tickets}
        encontrados_ref = {str(t["ticket_ref"]) for t in tickets}
        print(f"\nTickets creados en Odoo en 3 meses (todos los clientes): {total_3m}")
        print(f"IDs por URL/Migrado: {len(ids)} (existen en Odoo: {len(set(ids) & encontrados_id)})")
        print(f"Refs por título: {len(refs)} (existen en Odoo: {len(set(refs) & encontrados_ref)})")
        todos_ids = sorted(encontrados_id)
        mensajes = sr(
            "mail.message",
            {
                "domain": [("model", "=", "helpdesk.ticket"), ("res_id", "in", todos_ids)],
                "fields": ["id", "res_id", "body", "message_type", "subtype_id", "date"],
                "order": "date asc",
            },
        )
    for t in tickets:
        hilo = [m for m in mensajes if m["res_id"] == t["id"]]
        (DESTINO / f"ticket-{t['id']}.json").write_text(
            json.dumps({"ticket": t, "mensajes": hilo}, ensure_ascii=False), encoding="utf-8"
        )
    print(f"\n== TICKETS enlazados por tarjetas recientes: {len(tickets)}")
    c2: Counter[str] = Counter()
    for t in tickets:
        hilo = [m for m in mensajes if m["res_id"] == t["id"]]
        c2["con_tipo"] += bool(t.get("ticket_type_id"))
        c2["ref==id"] += str(t["ticket_ref"]) == str(t["id"])
        c2["con_bc-reply"] += any("[bc-reply]" in (m.get("body") or "") for m in hilo)
        c2["con_antecedentes_en_texto"] += False
        c2["mas_de_20_mensajes"] += len(hilo) > 20
        c2["cerrados"] += bool(t.get("close_date"))
    for k, v in sorted(c2.items()):
        print(f"   {k}: {v}")
    print("   diferencia ref-id:", dict(Counter(int(t["ticket_ref"]) - t["id"] for t in tickets)))
    print("   mensajes por ticket (min/mediana/max):", end=" ")
    cuentas = sorted(sum(1 for m in mensajes if m["res_id"] == t["id"]) for t in tickets)
    if cuentas:
        print(cuentas[0], cuentas[len(cuentas) // 2], cuentas[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
