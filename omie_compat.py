"""
Ponte para código legado: não nomeie como `omie.py` (conflita com o pacote `omie`).

Uso: `from omie_compat import OmieClient`
Ou preferível: `pip install -e .` e `from omie.sync import OmieClient`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from omie.sync import OmieClient  # noqa: E402

__all__ = ["OmieClient"]
