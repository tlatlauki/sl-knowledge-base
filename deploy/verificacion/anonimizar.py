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
from collections import Counter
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
# El nombre del cliente aparece también dentro de otras palabras (dominios, usuarios,
# nombres de archivo), así que se sustituye como subcadena y antes que todo lo demás.
RE_CLIENTE = re.compile("|".join(re.escape(c) for c in CLIENTE), re.IGNORECASE)
# Desplazamiento por número de dígitos: conserva diferencias (ref = id + 1) y el orden.
DESPLAZAMIENTO = {5: 7000, 6: 70000, 7: 700000, 8: 7000000, 9: 70000000}
DESPLAZAMIENTO_LARGO = 4_000_000_000
# Partes de nombre que no son nombres (se descartan al armar los reemplazos).
NO_NOMBRES = {"com", "www", "net", "org", "mx", "http", "https", "del", "los", "las", "the", "and"}
# Modo estricto: en todos los valores de texto (salvo los estructurales) se sustituye toda
# palabra con mayúscula inicial que no aparezca también en minúscula, como palabra suelta, en
# los datos, y que no esté permitida. Los nombres propios casi nunca aparecen así, de modo que
# este modo atrapa los que la lista no incluía.
CLAVES_ESTRUCTURA = {"type", "status", "model", "message_type", "kind", "inherits_status"}


def es_estructural(clave: str) -> bool:
    return clave in CLAVES_ESTRUCTURA or clave.endswith(("_url", "_at", "_sgid")) or clave == "url"
# Nombres propios y términos del método que se conservan siempre.
PERMITIDOS_BASE = {
    "odoo", "basecamp", "helpdesk", "customer", "care", "api", "url", "reply", "ticket",
    "análisis", "ejecución", "seguimiento", "migrado", "cliente", "prioridad", "responsable",
    "detalle", "descripción", "antecedentes", "enlace", "fecha", "done", "resuelto", "triage",
    "contexto", "hola", "gracias", "saludos", "buen", "buenos", "buenas", "wordpress",
    "google", "cloudflare", "shopify", "magento",
}
PREFIJOS_SINTETICOS = (
    "Persona", "Nombre", "Término", "Organización", "ClienteDemo", "Reservado", "TOKEN",
)
RE_MAYUSCULA = re.compile(r"(?<![\w./:])[A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ]{2,}(?![\w/]|::)")
# URLs que se conservan (con ids desplazados) porque el parser de ligas las necesita.
# Cualquier otra URL puede llevar direcciones o nombres y se sustituye completa.
RE_URL = re.compile(r"https?://[^\s\"'<>)\\]+")
HOSTS_CONSERVADOS = ("basecamp.com", "basecampapi.com", "37signals.com", "odoo.com")
# Claves cuyo valor es un identificador firmado o una llave de almacenamiento: se redactan
# completas aunque sean más cortas que el umbral de RE_TOKEN.
CLAVES_SECRETAS = {"key", "sgid", "attachable_sgid", "signed_id", "access_token", "token"}
# Palabra en minúscula suelta: no forma parte de usuarios, archivos, slugs ni correos.
RE_MINUSCULA = re.compile(r"(?<![\w.@_/-])[a-záéíóúñ]{3,}(?![\w.@_/-])")
RE_PARTES = re.compile(r"(<[^>]*>|https?://\S+)")


def vocabulario_minusculas(textos: list[str]) -> set[str]:
    """Vocabulario común: palabras que aparecen en minúscula al menos 3 veces y al menos la
    mitad de las veces que aparecen con mayúscula. Un nombre de pila puede colarse en
    minúscula unas pocas veces, pero no con esa proporción."""
    minusculas: Counter[str] = Counter()
    mayusculas: Counter[str] = Counter()
    for t in textos:
        sin_marcas = RE_CORREO.sub(" ", RE_PARTES.sub(" ", t))
        minusculas.update(RE_MINUSCULA.findall(sin_marcas))
        mayusculas.update(w.lower() for w in RE_MAYUSCULA.findall(sin_marcas))
    return {w for w, n in minusculas.items() if n >= 3 and n * 2 >= mayusculas[w]}


def textos_de(nodo: Any) -> list[str]:
    if isinstance(nodo, dict):
        return [t for v in nodo.values() for t in textos_de(v)]
    if isinstance(nodo, list):
        return [t for v in nodo for t in textos_de(v)]
    return [nodo] if isinstance(nodo, str) else []


class Anonimizador:
    def __init__(
        self,
        terminos: dict[str, Any],
        palabras_estructura: set[str] | None = None,
        vocabulario: set[str] | None = None,
    ) -> None:
        """`palabras_estructura`: palabras de las claves JSON; nunca se sustituyen.

        `vocabulario`: palabras comunes en minúscula. Si se da, se activa el modo estricto
        en los campos de texto libre.
        """
        permitidos = {p.lower() for p in terminos.get("permitidos", [])}
        self.permitidos = PERMITIDOS_BASE | permitidos
        protegidas = {p.lower() for p in (palabras_estructura or set())} | NO_NOMBRES | permitidos
        self._vocabulario = vocabulario
        self._estrictas: dict[str, str] = {}
        self._correos: dict[str, str] = {}
        self._tokens: dict[str, str] = {}
        self._urls: dict[str, str] = {}
        pares: dict[str, str] = {}

        def es_permitido(termino: str) -> bool:
            # Un dominio como "yalo.ai" se conserva si "yalo" está permitido.
            return termino.lower() in protegidas or termino.lower().split(".")[0] in permitidos

        def agregar(grupo: list[str], plantilla: str) -> None:
            for i, termino in enumerate(sorted(set(grupo), key=str.lower), start=1):
                limpio = termino.strip()
                if limpio and not limpio.isdigit() and not es_permitido(limpio):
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

    def _url(self, m: re.Match[str]) -> str:
        url = m.group(0)
        host = re.sub(r"^https?://([^/:?#]+).*", r"\1", url).lower()
        if host.endswith(HOSTS_CONSERVADOS) and "odoo.com" not in host:
            return url
        if host.endswith("odoo.com"):
            # Instancia de Odoo del cliente: se conserva la ruta (ids, modelo) y cambia el host.
            return re.sub(r"^https?://[^/]+", "https://odoo.ejemplo.test", url)
        if url not in self._urls:
            self._urls[url] = f"https://enlace-{len(self._urls) + 1}.ejemplo.test/"
        return self._urls[url]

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

    def _estricta(self, m: re.Match[str]) -> str:
        palabra = m.group(0)
        minuscula = palabra.lower()
        if (
            # Siglas cortas (API, SKU, DKIM) se conservan; las palabras largas en mayúsculas
            # suelen ser marcas o productos del cliente y pasan por la misma regla.
            (palabra.isupper() and len(palabra) <= 4)
            or palabra.startswith(PREFIJOS_SINTETICOS)
            or minuscula in self.permitidos
            or (self._vocabulario is not None and minuscula in self._vocabulario)
        ):
            return palabra
        if minuscula not in self._estrictas:
            self._estrictas[minuscula] = f"Término{900 + len(self._estrictas) + 1}"
        return self._estrictas[minuscula]

    def _modo_estricto(self, valor: str) -> str:
        # Las etiquetas HTML y las URLs no se tocan; solo el texto entre ellas.
        partes = RE_PARTES.split(valor)
        for i in range(0, len(partes), 2):
            partes[i] = RE_MAYUSCULA.sub(self._estricta, partes[i])
        return "".join(partes)

    def texto(self, valor: str, estricto: bool = False) -> str:
        valor = RE_CLIENTE.sub(
            lambda m: "ClienteDemo" if m.group(0)[0].isupper() else "clientedemo", valor
        )
        valor = RE_CORREO.sub(lambda m: self._correo(m.group(0)), valor)
        valor = RE_URL.sub(self._url, valor)
        valor = RE_TOKEN.sub(lambda m: self._token(m.group(0)), valor)
        if self._patron is not None:
            valor = self._patron.sub(lambda m: self._pares[m.group(0).lower()], valor)
        if estricto and self._vocabulario is not None:
            valor = self._modo_estricto(valor)
        return RE_NUMERO.sub(self._numero, valor)

    def objeto(self, nodo: Any, clave: str = "") -> Any:
        if isinstance(nodo, dict):
            return {k: self.objeto(v, k) for k, v in nodo.items()}
        if isinstance(nodo, list):
            return [self.objeto(v, clave) for v in nodo]
        if isinstance(nodo, str) and clave in CLAVES_SECRETAS and nodo:
            return self._token(nodo)
        if isinstance(nodo, str):
            return self.texto(nodo, estricto=not es_estructural(clave))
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
    vocabulario = vocabulario_minusculas(textos_de(datos_reales))
    anon = Anonimizador(terminos, palabras_de_claves(datos_reales), vocabulario)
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
    # Lo permitido es público por decisión de Dario; la CI lo usa para verificar el modo estricto.
    (SINTETICOS / "_permitidos.json").write_text(
        json.dumps(sorted(anon.permitidos), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Fixtures sintéticos escritos: {escritos}; palabras sustituidas por modo estricto: "
          f"{len(anon._estrictas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
