"""Pruebas del anonimizador y de los fixtures sintéticos (RM-PRE-05)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from anonimizar import HOSTS_CONSERVADOS, Anonimizador, palabras_de_claves

RAIZ = Path(__file__).resolve().parents[1]
REAL = RAIZ / "tests" / "fixtures" / "real"
SINTETICOS = RAIZ / "tests" / "fixtures" / "sinteticos"
TERMINOS = REAL / "terminos-sensibles.json"

RE_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
RE_TELEFONO = re.compile(
    r"(?<![\w/-])(?:\+?52[\s.-]?)?(?:\d{2}[\s.-]\d{4}[\s.-]\d{4}|\d{3}[\s.-]\d{3}[\s.-]\d{4})(?![\w/-])"
)
RE_TOKEN_LARGO = re.compile(r"(?<![\w-])[A-Za-z0-9_+=-]{40,}(?![\w-])")


def _terminos_ejemplo() -> dict[str, Any]:
    return {
        "personas": ["Ana Pérez"],
        "organizaciones": ["Acme SA"],
        "partes_de_nombre": ["Ana", "Pérez"],
        "correos": ["ana@acme.com"],
        "telefonos": ["55 1234 5678"],
        "dominios": ["acme.com"],
        "ips": ["10.0.0.5"],
        "candidatos": {"Zeus": 4},
        "extra": ["Proyecto Rayo"],
    }


def test_sustituye_cada_categoria() -> None:
    a = Anonimizador(_terminos_ejemplo())
    texto = (
        "Ana Pérez (ana@acme.com, 55 1234 5678) de Acme SA usa https://acme.com/x "
        "en 10.0.0.5 con Zeus y Proyecto Rayo."
    )
    salida = a.texto(texto)
    for original in ("Ana", "Pérez", "acme", "55 1234 5678", "10.0.0.5", "Zeus", "Rayo"):
        assert original.lower() not in salida.lower(), original


def test_conserva_relaciones_numericas() -> None:
    a = Anonimizador({})
    id_ticket, ref = 12069, 12070
    assert a.entero(ref) - a.entero(id_ticket) == ref - id_ticket
    assert a.texto("ticket #12070 (id 12069)") == (
        f"ticket #{a.entero(12070)} (id {a.entero(12069)})"
    )
    assert a.entero(42) == 42  # las cantidades pequeñas no cambian


def test_misma_entrada_misma_salida() -> None:
    a = Anonimizador(_terminos_ejemplo())
    assert a.texto("ana@acme.com y otro@x.com") == a.texto("ana@acme.com y otro@x.com")
    assert a.texto("otro@x.com") != a.texto("tercero@x.com")


def test_enmascara_tokens_largos() -> None:
    a = Anonimizador({})
    secreto = "abcdefghij" * 5  # cadena larga sin significado, construida en la prueba
    assert secreto not in a.texto(f"sgid {secreto}")


def test_recorre_estructuras_anidadas() -> None:
    a = Anonimizador(_terminos_ejemplo())
    dato = {"creator": {"name": "Ana Pérez", "id": 1234567}, "lista": [10000, "ana@acme.com"]}
    salida = json.dumps(a.objeto(dato), ensure_ascii=False)
    assert "Ana" not in salida
    assert "acme" not in salida
    assert "1234567" not in salida


def _valores(nodo: Any) -> str:
    """Texto de todos los valores del JSON, sin las claves (que son estructura)."""
    if isinstance(nodo, dict):
        return "\n".join(_valores(v) for v in nodo.values())
    if isinstance(nodo, list):
        return "\n".join(_valores(v) for v in nodo)
    return str(nodo)


def _archivos() -> list[Path]:
    return sorted(SINTETICOS.glob("*.json"))


def test_sinteticos_no_tienen_correos_ni_telefonos_ni_tokens() -> None:
    for f in _archivos():
        texto = f.read_text("utf-8")
        for correo in RE_CORREO.findall(texto):
            assert correo.endswith("@ejemplo.test"), f"{f.name}: {correo}"
        telefonos = [m for m in RE_TELEFONO.findall(texto) if not m.startswith("55 5550 ")]
        assert not telefonos, f.name
        for token in RE_TOKEN_LARGO.findall(texto):
            assert token.startswith("TOKEN-REDACTADO"), f"{f.name}: {token[:10]}"


def test_urls_externas_se_sustituyen() -> None:
    a = Anonimizador({})
    salida = a.texto("ver https://www.google.com/maps/place/Calle+Real+12 y https://x.odoo.com/odoo/helpdesk.ticket/12069")
    assert "google" not in salida and "Calle" not in salida
    assert f"https://odoo.ejemplo.test/odoo/helpdesk.ticket/{a.entero(12069)}" in salida


def test_modo_estricto_sustituye_nombres_fuera_de_vocabulario() -> None:
    a = Anonimizador({}, vocabulario={"buen", "día", "revisamos"})
    salida = a.objeto({"body": "Buen día, Rigoberto: revisamos el caso."})
    assert "Rigoberto" not in salida["body"]
    assert salida["body"].startswith("Buen día, ")
    assert a.objeto({"type": "Kanban::Card"}) == {"type": "Kanban::Card"}


def test_nombre_del_cliente_se_sustituye_tambien_dentro_de_palabras() -> None:
    a = Anonimizador({})
    salida = a.texto("embajadores_carnemart en bafarmktc.com y Informe%20Carnemart.docx")
    assert not re.search(r"carnemar|bafar", salida, re.IGNORECASE)


def test_sinteticos_no_nombran_al_cliente() -> None:
    for f in _archivos():
        assert not re.search(r"carnemar|bafar", f.read_text("utf-8"), re.IGNORECASE), f.name


def test_redacta_llaves_de_almacenamiento() -> None:
    a = Anonimizador({})
    valor_corto = "k" * 32
    salida = a.objeto({"key": valor_corto, "sgid": "corto"})
    assert salida["key"].startswith("TOKEN-REDACTADO")
    assert salida["sgid"].startswith("TOKEN-REDACTADO")


def test_sinteticos_solo_tienen_urls_permitidas() -> None:
    permitidos = ("ejemplo.test", *HOSTS_CONSERVADOS)
    for f in _archivos():
        for url in re.findall(r"https?://([^/\s\"'<>\\]+)", f.read_text("utf-8")):
            assert url.lower().endswith(permitidos), f"{f.name}: {url}"


def test_sinteticos_conservan_relacion_ref_id() -> None:
    tickets = [f for f in _archivos() if f.name.startswith("ticket-")]
    for f in tickets:
        ticket = json.loads(f.read_text("utf-8"))["ticket"]
        assert int(ticket["ticket_ref"]) - int(ticket["id"]) in (0, 1), f.name


@pytest.mark.skipif(not TERMINOS.exists(), reason="requiere los datos reales locales")
def test_sinteticos_no_contienen_ningun_termino_de_la_lista() -> None:
    terminos = json.loads(TERMINOS.read_text("utf-8"))
    lista: list[str] = []
    for grupo in (
        "personas",
        "organizaciones",
        "partes_de_nombre",
        "correos",
        "telefonos",
        "dominios",
        "ips",
        "extra",
    ):
        lista += terminos.get(grupo, [])
    lista += list(terminos.get("candidatos", {}))
    lista += ["Carnemart", "Carnemar", "Bafar"]
    # Las palabras de claves JSON, los números y las partes que no son nombres no se sustituyen.
    reales = [json.loads(f.read_text("utf-8")) for f in sorted(REAL.glob("t*-*.json"))]
    protegidas = {p.lower() for p in palabras_de_claves(reales)} | {"com", "www"}
    protegidas |= {p.lower() for p in terminos.get("permitidos", [])}
    lista = [t for t in lista if t.strip().lower().split(".")[0] not in protegidas]
    lista = [t for t in lista if not t.strip().isdigit() and t.strip().lower() not in protegidas]
    contenido = "\n".join(_valores(json.loads(f.read_text("utf-8"))) for f in _archivos())
    for termino in {t.strip() for t in lista if len(t.strip()) >= 3}:
        patron = re.compile(rf"(?<!\w){re.escape(termino)}(?!\w)", re.IGNORECASE)
        assert not patron.search(contenido), "queda un término de la lista en los sintéticos"
