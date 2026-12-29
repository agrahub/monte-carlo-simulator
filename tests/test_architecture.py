"""Architecture boundary tests enforcing NFR-001 layer isolation."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src" / "monte_carlo_simulator"


def _imported_roots(module_path: Path) -> set[str]:
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            roots.add(node.module.split(".")[0])
    return roots


def test_core_modules_do_not_import_ui_libraries() -> None:
    for filename in ("data.py", "models.py", "metrics.py", "explanations.py"):
        imports = _imported_roots(SRC_DIR / filename)
        assert "streamlit" not in imports, f"{filename} must not import streamlit"
        assert "plotly" not in imports, f"{filename} must not import plotly"


def test_yfinance_isolated_to_data_module() -> None:
    for filename in ("models.py", "metrics.py", "charts.py", "explanations.py"):
        imports = _imported_roots(SRC_DIR / filename)
        assert "yfinance" not in imports, f"{filename} must not import yfinance"


def test_charts_does_not_import_streamlit() -> None:
    imports = _imported_roots(SRC_DIR / "charts.py")
    assert "streamlit" not in imports


def test_no_legacy_global_numpy_seed() -> None:
    for py_file in SRC_DIR.glob("*.py"):
        source = py_file.read_text(encoding="utf-8")
        assert "np.random.seed(" not in source, (
            f"{py_file.name} must use np.random.default_rng instead of np.random.seed"
        )
