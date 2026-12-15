# NI rent

Aplikacja do rozliczania najmowanych mieszkań.

## Getting started

- Używając *Python3.12* utwórz *venv* i zainstaluj zależności

```sh
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

- (alternatywnie skorzystaj z narzędzia **uv**)

```cmd
uv sync
```

## Change log

- 2026-12-15 — Docstrings in `src/manager.py` and `src/models.py`: added field descriptions (`Attributes`) to every class and `Args`/`Returns`/`Raises` to every method. No code changed; tests pass (22 passed, 1 skipped). Next step: generate the docs with `pdoc src` and check how they render.
