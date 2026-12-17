"""RM-PRE-05 (T-14, paso 1): detecta términos sensibles en los datos reales locales.

Lee `tests/fixtures/real/*.json` y escribe `tests/fixtures/real/terminos-sensibles.json`
(ignorado por Git) para que Dario lo revise antes de anonimizar. No imprime los términos,
solo cuántos encontró por categoría.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from typing import Any

from _comun import RAIZ

REAL = RAIZ / "tests" / "fixtures" / "real"
SALIDA = REAL / "terminos-sensibles.json"

RE_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Solo formatos de teléfono con separadores o prefijo +52; los números largos sin separar
# suelen ser ids de Odoo o Basecamp y no se tocan.
RE_TELEFONO = re.compile(
    r"(?<![\d/])(?:\+?52[\s.-]?)?(?:\d{2}[\s.-]\d{4}[\s.-]\d{4}|\d{3}[\s.-]\d{3}[\s.-]\d{4}"
    r"|\(\d{2,3}\)\s?\d{3,4}[\s.-]?\d{4})(?![\d/])"
)
# Palabra capitalizada precedida por una palabra en minúscula: aparece a media oración.
RE_MEDIA_ORACION = re.compile(r"(?<=[a-záéíóúñ,] )[A-ZÁÉÍÓÚÑ][\wáéíóúñ]{2,}\b")
RE_URL = re.compile(r"https?://[^\s\"'<>)]+")
RE_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
RE_PALABRA = re.compile(r"\b[A-ZÁÉÍÓÚÑ][\wáéíóúñ]{2,}\b")
# Claves de Odoo cuyo valor es [id, nombre] y nombra a una persona u organización.
CLAVES_ODOO = {
    "partner_id",
    "commercial_partner_id",
    "user_id",
    "author_id",
    "create_uid",
    "write_uid",
}
# Palabras capitalizadas que son del método o del idioma y no se deben anonimizar.
NEUTRAS = {
    "Odoo", "Basecamp", "Hola", "Gracias", "Saludos", "Buen", "Buenos", "Buenas", "Quedo",
    "Análisis", "Ejecución", "Seguimiento", "Migrado", "Cliente", "Prioridad", "Responsable",
    "Fecha", "Descripción", "Detalle", "Antecedentes", "Enlace", "Helpdesk", "Customer", "Care",
    "Resuelto", "Done", "Triage", "Contexto", "Esto", "Para", "Con", "Por", "Que", "Los", "Las",
    "Una", "Uno", "Este", "Esta", "Estos", "Estas", "Favor", "Ticket", "Tarjeta", "Correo",
    "Sitio", "Página", "Pagina", "Producción", "Staging", "Desarrollo", "WordPress", "Google",
    "Cloudflare", "Shopify", "Magento", "PHP", "SQL", "HTML", "CSS", "API", "URL", "SMTP",
}


def recorrer(nodo: Any, personas: Counter[str], orgs: Counter[str], textos: list[str]) -> None:
    if isinstance(nodo, dict):
        if "name" in nodo and ("email_address" in nodo or "attachable_sgid" in nodo):
            personas[str(nodo["name"]).strip()] += 1
        if nodo.get("type") == "Project" and "name" in nodo:
            orgs[str(nodo["name"]).strip()] += 1
        for k, v in nodo.items():
            if (
                k in CLAVES_ODOO
                and isinstance(v, list)
                and len(v) == 2
                and isinstance(v[1], str)
            ):
                (orgs if k in ("partner_id", "commercial_partner_id") else personas)[
                    re.sub(r"\s*\(.*?\)\s*$", "", v[1]).strip()
                ] += 1
            recorrer(v, personas, orgs, textos)
    elif isinstance(nodo, list):
        for v in nodo:
            recorrer(v, personas, orgs, textos)
    elif isinstance(nodo, str):
        textos.append(nodo)


def main() -> int:
    personas: Counter[str] = Counter()
    orgs: Counter[str] = Counter()
    textos: list[str] = []
    archivos = sorted(REAL.glob("tarjeta-*.json")) + sorted(REAL.glob("ticket-*.json"))
    if not archivos:
        sys.exit("No hay archivos reales. Ejecuta armar_muestra.py primero.")
    for f in archivos:
        recorrer(json.loads(f.read_text("utf-8")), personas, orgs, textos)
    todo = "\n".join(re.sub(r"<[^>]+>", " ", t) for t in textos)
    sin_urls = RE_URL.sub(" ", todo)

    correos = Counter(c.lower() for c in RE_CORREO.findall(todo))
    telefonos = Counter(t.strip() for t in RE_TELEFONO.findall(sin_urls))
    urls = Counter(RE_URL.findall(todo))
    dominios = Counter(re.sub(r"^https?://([^/:]+).*", r"\1", u) for u in urls.elements())
    ips = Counter(RE_IP.findall(todo))

    ya = {p.lower() for p in personas} | {o.lower() for o in orgs}
    totales = Counter(RE_PALABRA.findall(sin_urls))
    medias = Counter(RE_MEDIA_ORACION.findall(sin_urls))
    candidatos = {
        w: n
        for w, n in totales.most_common()
        if n >= 3
        and medias[w] * 10 >= n * 6
        and w not in NEUTRAS
        and w.lower() not in ya
    }
    # Tokens sueltos de nombres ya detectados (nombre de pila, apellido).
    partes = {
        t for nombre in list(personas) + list(orgs) for t in re.split(r"[\s,.-]+", nombre) if len(t) > 2
    }
    salida = {
        "_instrucciones": (
            "Revisa este archivo. Todo lo que quede en 'candidatos' se sustituirá, así que borra "
            "de ahí lo que NO sea sensible (palabras comunes) y agrega a 'extra' lo que falte "
            "(alias, sucursales, sistemas internos, nombres de código). Los grupos personas, "
            "organizaciones, partes_de_nombre, correos, telefonos, dominios e ips se anonimizan "
            "siempre; si alguno sobra, bórralo."
        ),
        "personas": sorted(personas),
        "organizaciones": sorted(orgs),
        "partes_de_nombre": sorted(partes),
        "correos": sorted(correos),
        "telefonos": sorted(telefonos),
        "dominios": sorted(dominios),
        "ips": sorted(ips),
        "candidatos": candidatos,
        "extra": [],
    }
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Archivos leídos: {len(archivos)}")
    for clave in ("personas", "organizaciones", "partes_de_nombre", "correos", "telefonos", "dominios", "ips"):
        print(f"  {clave}: {len(salida[clave])}")
    print(f"  candidatos por revisar: {len(candidatos)}")
    print(f"Archivo: {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
