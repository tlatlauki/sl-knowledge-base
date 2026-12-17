"""Revisión previa al commit: busca términos de la lista local en lo preparado en Git.

Lee `tests/fixtures/real/terminos-sensibles.json` (ignorado por Git) y las líneas agregadas
de `git diff --cached`. Imprime solo conteos por grupo, nunca los términos.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys

from _comun import RAIZ

GRUPOS = (
    "personas",
    "organizaciones",
    "partes_de_nombre",
    "correos",
    "telefonos",
    "dominios",
    "ips",
    "extra",
)


def main() -> int:
    terminos = json.loads(
        (RAIZ / "tests" / "fixtures" / "real" / "terminos-sensibles.json").read_text("utf-8")
    )
    diff = subprocess.run(
        ["git", "diff", "--cached", "-U0"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=RAIZ,
        check=True,
    ).stdout
    # Solo los datos (fixtures y documentos); el código nombra al cliente a propósito para
    # poder sustituirlo, y ese nombre ya es público en `Requerimientos/`.
    lineas: list[str] = []
    archivo = ""
    for ln in diff.splitlines():
        if ln.startswith("+++ "):
            archivo = ln[6:]
        elif ln.startswith("+") and not archivo.endswith(".py"):
            lineas.append(ln)
    agregado = "\n".join(lineas)
    permitidos = {p.lower() for p in terminos.get("permitidos", [])}
    fugas: dict[str, int] = {}
    for grupo in GRUPOS:
        for termino in terminos.get(grupo, []):
            t = termino.strip()
            if len(t) < 4 or t.isdigit() or t.lower().split(".")[0] in permitidos:
                continue
            if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", agregado, re.IGNORECASE):
                fugas[grupo] = fugas.get(grupo, 0) + 1
    cliente = len(re.findall(r"carnemar|bafar", agregado, re.IGNORECASE))
    print(f"Términos de la lista en lo preparado: {fugas or 'ninguno'}")
    print(f"Menciones del cliente: {cliente}")
    return 1 if fugas or cliente else 0


if __name__ == "__main__":
    sys.exit(main())
