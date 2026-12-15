"""RM-PRE-09: envía un correo de prueba por la API de Resend."""

from __future__ import annotations

import sys

import httpx
from _comun import Informe, cargar_env, requerir


def main() -> int:
    env = cargar_env()
    requerir(env, "RESEND_API_KEY", "RESEND_FROM", "RESEND_TEST_TO")
    informe = Informe("resend", [env["RESEND_API_KEY"]])
    r = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {env['RESEND_API_KEY']}"},
        json={
            "from": env["RESEND_FROM"],
            "to": [env["RESEND_TEST_TO"]],
            "subject": "Prueba de la base de conocimiento (RM-PRE-09)",
            "text": "Correo de prueba de la plataforma. Revisa que llegó a la bandeja de entrada.",
        },
        timeout=30,
    )
    ok = r.status_code in (200, 201)
    informe.linea(f"[{'OK' if ok else 'FALLA'}] envío por Resend: HTTP {r.status_code}")
    if not ok:
        informe.linea(f"      {r.text[:200]}")
    else:
        informe.linea("      Confirma manualmente que llegó a la bandeja de entrada y no a spam.")
    informe.guardar()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
