# Makefile mínimo para construir la documentación con Sphinx.
#
# Uso:
#   make html       # construye docs/_build/html
#   make strict     # trata los warnings como errores
#   make clean      # elimina la salida generada

SPHINXOPTS    ?=
SPHINXBUILD   ?= $(if $(wildcard ../envs/csienv/bin/sphinx-build),../envs/csienv/bin/sphinx-build,sphinx-build)
SOURCEDIR      = .
BUILDDIR       = _build

.PHONY: help html strict clean linkcheck

help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS)

html:
	@$(SPHINXBUILD) -b html "$(SOURCEDIR)" "$(BUILDDIR)/html" $(SPHINXOPTS)

strict:
	@$(SPHINXBUILD) -b html -W --keep-going "$(SOURCEDIR)" "$(BUILDDIR)/html" $(SPHINXOPTS)

linkcheck:
	@$(SPHINXBUILD) -b linkcheck "$(SOURCEDIR)" "$(BUILDDIR)/linkcheck" $(SPHINXOPTS)

clean:
	@rm -rf "$(BUILDDIR)"
