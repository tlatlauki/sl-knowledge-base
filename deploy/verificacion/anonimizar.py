"""RM-PRE-05 (T-14): genera fixtures sintéticos a partir de los datos reales locales.

Lee `tests/fixtures/real/{tarjeta,ticket}-*.json` y `terminos-sensibles.json` (todo ignorado
por Git) y escribe `tests/fixtures/sinteticos/`. Conserva la estructura, los formatos y las
relaciones numéricas (por ejemplo, referencia visible = id + 1). Cambia nombres, correos,
teléfonos, dominios, IPs, tokens y los términos de la lista.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from _comun import RAIZ

REAL = RAIZ / "tests" / "fixtures" / "real"
SINTETICOS = RAIZ / "tests" / "fixtures" / "sinteticos"

RE_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
RE_TOKEN = re.compile(r"(?<![\w-])[A-Za-z0-9_+=-]{40,}(?![\w-])")
RE_NUMERO = re.compile(r"(?<!\d)\d{5,}(?!\d)")
# Términos del cliente que se sustituyen siempre por ClienteDemo.
CLIENTE = ("Carnemart", "Carnemar", "Grupo Bafar", "Bafar")
# Desplazamiento por número de dígitos: conserva diferencias (ref = id + 1) y el orden.
DESPLAZAMIENTO = {5: 7000, 6: 70000, 7: 700000, 8: 7000000, 9: 70000000}
DESPLAZAMIENTO_LARGO = 4_000_000_000
# Partes de nombre que no son nombres (se descartan al armar los reemplazos).
NO_NOMBRES = {"com", "www", "net", "org", "mx", "http", "https", "del", "los", "las", "the", "and"}


class Anonimizador:
    def __init__(self, terminos: dict[str, Any], palabras_estructura: set[str] | None = None) -> None:
        """`palabras_estructura`: palabras de las claves JSON; nunca se sustituyen."""
        protegidas = {p.lower() for p in (palabras_estructura or set())} | NO_NOMBRES
        self._correos: dict[str, str] = {}
        self._tokens: dict[str, str] = {}
        pares: dict[str, str] = {}

        def agregar(grupo: list[str], plantilla: str) -> None:
            for i, termino in enumerate(sorted(set(grupo), key=str.lower), start=1):
                limpio = termino.strip()
                if limpio and not limpio.isdigit() and limpio.lower() not in protegidas:
                    pares.setdefault(termino.strip().lower(), plantilla.format(i))

        agregar(terminos.get("personas", []), "Persona {}")
        agregar(terminos.get("organizaciones", []), "Organización {}")
        agregar(terminos.get("partes_de_nombre", []), "Nombre{}")
        agregar(terminos.get("dominios", []), "dominio-{}.ejemplo.test")
        agregar(terminos.get("ips", []), "192.0.2.{}")
        agregar(terminos.get("telefonos", []), "55 5550 {:04d}")
        agregar(list(terminos.get("candidatos", [])), "Término{}")
        agregar(terminos.get("extra", []), "Reservado{}")
        for c in CLIENTE:
            pares[c.lower()] = "ClienteDemo"
        # Correos conocidos: persona-N@ejemplo.test
        for correo in sorted(set(terminos.get("correos", []))):
            self._correo(correo)
        orden = sorted(pares, key=len, reverse=True)
        if orden:
            patron = "|".join(re.escape(t) for t in orden)
            self._patron: re.Pattern[str] | None = re.compile(
                rf"(?<![\w]){'(?:' + patron + ')'}(?![\w])", re.IGNORECASE
            )
        else:
            self._patron = None
        self._pares = pares

    def _correo(self, correo: str) -> str:
        clave = correo.lower()
        if clave not in self._correos:
            self._correos[clave] = f"persona-{len(self._correos) + 1}@ejemplo.test"
        return self._correos[clave]

    def _token(self, token: str) -> str:
        if token not in self._tokens:
            self._tokens[token] = f"TOKEN-REDACTADO-{len(self._tokens) + 1}"
        return self._tokens[token]

    @staticmethod
    def entero(n: int) -> int:
        """Desplaza ids de 5 o más dígitos; el resto (cantidades, posiciones) no cambia."""
        digitos = len(str(abs(n)))
        if digitos < 5:
            return n
        return n + DESPLAZAMIENTO.get(digitos, DESPLAZAMIENTO_LARGO)

    @classmethod
    def _numero(cls, m: re.Match[str]) -> str:
        return str(cls.entero(int(m.group(0))))

    def texto(self, valor: str) -> str:
        valor = RE_CORREO.sub(lambda m: self._correo(m.group(0)), valor)
        valor = RE_TOKEN.sub(lambda m: self._token(m.group(0)), valor)
        if self._patron is not None:
            valor = self._patron.sub(lambda m: self._pares[m.group(0).lower()], valor)
        return RE_NUMERO.sub(self._numero, valor)

    def objeto(self, nodo: Any) -> Any:
        if isinstance(nodo, dict):
            return {k: self.objeto(v) for k, v in nodo.items()}
        if isinstance(nodo, list):
            return [self.objeto(v) for v in nodo]
        if isinstance(nodo, str):
            return self.texto(nodo)
        if isinstance(nodo, int) and not isinstance(nodo, bool):
            return self.entero(nodo)
        return nodo


def palabras_de_claves(nodo: Any) -> set[str]:
    palabras: set[str] = set()
    if isinstance(nodo, dict):
        for clave, valor in nodo.items():
            palabras |= {w for w in re.split(r"[_\W]+", clave) if w}
            palabras |= palabras_de_claves(valor)
    elif isinstance(nodo, list):
        for valor in nodo:
            palabras |= palabras_de_claves(valor)
    return palabras


def main() -> int:
    ruta = REAL / "terminos-sensibles.json"
    if not ruta.exists():
        sys.exit("Falta tests/fixtures/real/terminos-sensibles.json (detectar_terminos.py).")
    terminos = json.loads(ruta.read_text("utf-8"))
    origenes = sorted(REAL.glob("tarjeta-*.json")) + sorted(REAL.glob("ticket-*.json"))
    datos_reales = [json.loads(o.read_text("utf-8")) for o in origenes]
    anon = Anonimizador(terminos, palabras_de_claves(datos_reales))
    SINTETICOS.mkdir(parents=True, exist_ok=True)
    for viejo in SINTETICOS.glob("*.json"):
        viejo.unlink()
    escritos = 0
    for origen, real in zip(origenes, datos_reales, strict=True):
        datos = anon.objeto(real)
        nombre = anon.texto(origen.name)
        Path(SINTETICOS / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        escritos += 1
    print(f"Fixtures sintéticos escritos: {escritos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
