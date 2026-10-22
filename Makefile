# Shared targets for every Battle Cats suite repo (from bc-template).
# What each target does and why: docs/MAINTAINING.md.
#
# Python runs through uv and the pinned uv.lock. To use another interpreter
# with the same packages installed, run for example: make verify PY=python3

PY ?= uv run --frozen python

.PHONY: help verify lint test schemas dictionary dictionary-check claims claims-check \
	examples site-check social-preview social-check ship-check registry-schemas \
	registry-check fixtures-run

help:
	@echo "make verify          lint, tests, schemas, data dictionary, claims, examples, site, preview"
	@echo "make lint            ruff"
	@echo "make test            pytest, then node --test"
	@echo "make claims          rewrite claim markers from outputs, then list loose numbers"
	@echo "make examples        run every console example in README.md and docs/"
	@echo "make dictionary      regenerate docs/DATA_DICTIONARY.md"
	@echo "make social-preview  regenerate .github/social-preview.png"
	@echo "make ship-check      final gate before shipping (fails on the untouched template)"
	@echo "make registry-schemas regenerate the table schemas from registry/columns.yml"
	@echo "make fixtures-run    build, validate and package the SYNTHETIC fixtures (dry run)"

verify: lint registry-check test schemas dictionary-check claims-check examples site-check social-check
	@echo "verify: all checks passed"

lint:
	$(PY) -m ruff check .

test:
	$(PY) -m pytest
	@if command -v node >/dev/null 2>&1; then \
		node --test; \
	elif git ls-files -co --exclude-standard 2>/dev/null | grep -Eq '(\.test\.[cm]?js$$|(^|/)test/.*\.[cm]?js$$)'; then \
		echo "error: JavaScript tests exist but node is not installed" >&2; exit 1; \
	else \
		echo "note: node not found and no JavaScript tests; skipped node --test"; \
	fi

schemas:
	$(PY) tools/validate_schemas.py

dictionary:
	$(PY) tools/data_dictionary.py

dictionary-check:
	$(PY) tools/data_dictionary.py --check

claims:
	$(PY) tools/claims.py --write
	$(PY) tools/claims.py --lint-numbers

claims-check:
	$(PY) tools/claims.py

examples:
	$(PY) tools/examples.py

site-check:
	$(PY) tools/site_offline_check.py

social-preview:
	$(PY) tools/social_preview.py

social-check:
	$(PY) tools/social_preview.py --check

ship-check:
	$(PY) tools/ship_check.py

# bc-dataset: table schemas are generated from the registry (docs/MAINTAINING.md).
registry-schemas:
	$(PY) -m bc_dataset schemas

registry-check:
	$(PY) -m bc_dataset schemas --check

fixtures-run:
	rm -rf build/fixtures
	$(PY) -m bc_dataset run --input fixtures/SYNTHETIC_bcdata --work build/fixtures
