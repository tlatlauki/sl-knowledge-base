from pathlib import Path


def test_estructura_base() -> None:
    raiz = Path(__file__).resolve().parents[1]
    for carpeta in ("services", "specs", "eval", "tests/fixtures", "deploy", "docs"):
        assert (raiz / carpeta).is_dir(), carpeta
