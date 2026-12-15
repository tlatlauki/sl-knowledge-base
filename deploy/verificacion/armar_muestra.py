"""RM-PRE-05 (T-13): arma la muestra de fixtures a partir de `real/completo/`.

Trabaja solo con archivos locales ignorados por Git. Distribución acordada con Dario
(2026-12-15), sobre tarjetas creadas en los últimos 3 meses: 8 con `Migrado desde`,
6 solo con `(#ref)` en el título, 3 solo con URL de ticket y 3 sin marca. Los tickets son
los que enlazan esas tarjetas, más tickets con más de 20 mensajes y con notas `[bc-reply]`.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import UTC, datetime, timedelta
from typing import Any

from _comun import RAIZ

REAL = RAIZ / "tests" / "fixtures" / "real"
COMPLETO = REAL / "completo"
CUPOS = {"migrado": 8, "titulo_ref": 6, "url": 3, "sin_marca": 3}
MAX_TICKETS = 20
RE_REF = re.compile(r"\(#(\d{3,6})\)\s*$")
RE_URL = re.compile(r"helpdesk\.ticket/(\d+)")
RE_MIGRADO = re.compile(r"Migrado desde Odoo Helpdesk ticket #(\d+)")


def categoria(t: dict[str, Any]) -> str:
    d = t.get("description") or ""
    if "Migrado desde" in d:
        return "migrado"
    if RE_URL.search(d):
        return "url"
    if RE_REF.search(t["title"]):
        return "titulo_ref"
    return "sin_marca"


def main() -> int:
    if not COMPLETO.exists():
        sys.exit("Falta tests/fixtures/real/completo/. Ejecuta analizar_piloto.py primero.")
    corte = (datetime.now(UTC) - timedelta(days=92)).strftime("%Y-%m-%d")
    tarjetas = [json.loads(f.read_text("utf-8")) for f in sorted(COMPLETO.glob("tarjeta-*.json"))]
    tickets = {
        d["ticket"]["id"]: d
        for d in (json.loads(f.read_text("utf-8")) for f in sorted(COMPLETO.glob("ticket-*.json")))
    }
    por_ref = {str(d["ticket"]["ticket_ref"]): d["ticket"]["id"] for d in tickets.values()}
    recientes = [t for t in tarjetas if t["created_at"][:10] >= corte]
    grupos: dict[str, list[dict[str, Any]]] = {c: [] for c in CUPOS}
    for t in recientes:
        grupos[categoria(t)].append(t)

    elegidas: list[dict[str, Any]] = []
    for nombre, cupo in CUPOS.items():
        # Mezcla comentarios abundantes y escasos para cubrir hilos largos y cortos.
        grupo = sorted(grupos[nombre], key=lambda t: (len(t["_comentarios"]), t["id"]))
        paso = max(len(grupo) // cupo, 1)
        elegidas += grupo[::paso][:cupo]

    ids: list[int] = []
    for t in elegidas:
        d = t.get("description") or ""
        encontrados = {int(i) for i in RE_URL.findall(d) + RE_MIGRADO.findall(d)}
        if (m := RE_REF.search(t["title"])) and m.group(1) in por_ref:
            encontrados.add(por_ref[m.group(1)])
        ids += sorted(encontrados - set(ids))
    largos = sorted(
        (i for i, d in tickets.items() if len(d["mensajes"]) > 20 and i not in ids),
        key=lambda i: -len(tickets[i]["mensajes"]),
    )
    ids = (ids + largos[:3])[:MAX_TICKETS]

    for f in REAL.glob("*.json"):
        f.unlink()
    for t in elegidas:
        (REAL / f"tarjeta-{t['id']}.json").write_text(
            json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    for i in ids:
        (REAL / f"ticket-{i}.json").write_text(
            json.dumps(tickets[i], ensure_ascii=False, indent=2), encoding="utf-8"
        )
    conteo = {c: sum(1 for t in elegidas if categoria(t) == c) for c in CUPOS}
    print(f"Tarjetas: {len(elegidas)} {conteo}")
    print(
        f"Tickets: {len(ids)}; con más de 20 mensajes: "
        f"{sum(len(tickets[i]['mensajes']) > 20 for i in ids)}; "
        f"con bc-reply: {sum(any('[bc-reply]' in (m.get('body') or '') for m in tickets[i]['mensajes']) for i in ids)}"
    )
    shutil.rmtree(REAL / "__pycache__", ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
