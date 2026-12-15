"""RM-PRE-03: una llamada mínima por modelo de la sección 3.1, con store=false."""

from __future__ import annotations

import sys

import httpx
from _comun import Informe, cargar_env, requerir

MODELOS = {
    "llm.intent / llm.rerank / llm.notes_fallback / llm.classify": "gpt-6-luna",
    "llm.link_judge / alternativa": "gpt-6.1-terra",
    "llm.answer / llm.summary": "gpt-6.2-sol",
    "llm.judge / alternativa de answer": "gpt-6.2-astra",
}


def main() -> int:
    env = cargar_env()
    requerir(env, "OPENAI_API_KEY")
    informe = Informe("openai", [env["OPENAI_API_KEY"]])
    ok = True
    with httpx.Client(timeout=60) as http:
        for uso, modelo in MODELOS.items():
            r = http.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {env['OPENAI_API_KEY']}"},
                json={
                    "model": modelo,
                    "input": "Responde solo con la palabra: ok",
                    "store": False,
                    "max_output_tokens": 64,
                },
            )
            bueno = r.status_code == 200
            detalle = ""
            if not bueno:
                try:
                    detalle = r.json().get("error", {}).get("message", "")[:120]
                except ValueError:
                    detalle = r.text[:120]
            informe.linea(
                f"[{'OK' if bueno else 'FALLA'}] {modelo} ({uso}): HTTP {r.status_code} {detalle}"
            )
            ok &= bueno
    informe.guardar()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
