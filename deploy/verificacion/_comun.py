"""Utilidades compartidas por los scripts de verificación de la fase 0.

Los scripts leen `.env` (ignorado por Git), nunca imprimen secretos y guardan su
salida en `docs/evidencia/fase-0/salida-<nombre>.txt` (también ignorada por Git).
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EVIDENCIA = RAIZ / "docs" / "evidencia" / "fase-0"


def cargar_env() -> dict[str, str]:
    ruta = RAIZ / ".env"
    if not ruta.exists():
        sys.exit("No existe .env en la raíz del repositorio.")
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def requerir(env: dict[str, str], *claves: str) -> None:
    faltan = [c for c in claves if not env.get(c)]
    if faltan:
        sys.exit(f"Faltan variables en .env: {', '.join(faltan)}")


class Informe:
    """Acumula líneas de salida, las enmascara y las guarda como evidencia."""

    def __init__(self, nombre: str, secretos: list[str]) -> None:
        self.nombre = nombre
        self.secretos = [s for s in secretos if s]
        self.lineas: list[str] = []

    def _limpiar(self, texto: str) -> str:
        for secreto in self.secretos:
            texto = texto.replace(secreto, "***")
        return texto

    def linea(self, texto: str) -> None:
        texto = self._limpiar(texto)
        print(texto)
        self.lineas.append(texto)

    def guardar(self) -> None:
        EVIDENCIA.mkdir(parents=True, exist_ok=True)
        destino = EVIDENCIA / f"salida-{self.nombre}.txt"
        destino.write_text("\n".join(self.lineas) + "\n", encoding="utf-8")
