"""Configuración de Sphinx para la documentación de CSI-ESP.

La documentación combina páginas escritas en Markdown (MyST) con la
referencia de API generada automáticamente desde el código fuente con
``sphinx-autoapi``.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

# --------------------------------------------------------------------------- #
# Información del proyecto
# --------------------------------------------------------------------------- #
project = "CSI-ESP"
author = "Equipo CSI-ESP"
copyright = "2026, Equipo CSI-ESP"
release = "0.1.0"
version = "0.1"

# --------------------------------------------------------------------------- #
# Extensiones
# --------------------------------------------------------------------------- #
extensions = [
    "myst_parser",
    "sphinx.ext.mathjax",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinxcontrib.mermaid",
    "autoapi.extension",
]

source_suffix = {
    ".md": "markdown",
    ".rst": "restructuredtext",
}
master_doc = "index"
language = "es"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# --------------------------------------------------------------------------- #
# MyST / Markdown
# --------------------------------------------------------------------------- #
myst_enable_extensions = [
    "amsmath",
    "colon_fence",
    "deflist",
    "dollarmath",
    "tasklist",
]
myst_heading_anchors = 3

# --------------------------------------------------------------------------- #
# Diagramas Mermaid
# --------------------------------------------------------------------------- #
mermaid_version = "11.4.1"

# --------------------------------------------------------------------------- #
# AutoAPI: referencia generada desde el código
# --------------------------------------------------------------------------- #
autoapi_type = "python"
autoapi_dirs = [str(SRC_DIR.resolve())]
autoapi_root = "api/autoapi"
autoapi_add_toctree = False
autoapi_member_order = "alphabetical"
autoapi_options = [
    "members",
    "undoc-members",
    "show-inheritance",
    "show-module-summary",
]
autoapi_ignore = [
    "*/wsgi.py",
    "*/flask_serial.egg-info/*",
    "*/__pycache__/*",
]

# --------------------------------------------------------------------------- #
# Autodoc / docstrings
# --------------------------------------------------------------------------- #
autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = True
napoleon_include_init_with_doc = False
napoleon_use_rtype = True

# --------------------------------------------------------------------------- #
# Salida HTML
# --------------------------------------------------------------------------- #
html_theme = "furo"
html_title = "CSI-ESP · Documentación"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_theme_options = {
    "sidebar_hide_name": False,
    "navigation_with_keys": True,
}
