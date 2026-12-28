.PHONY: install test test-backend lint api web seed check-boundaries check-migrations quality compose-up compose-down openapi

PYTHON ?= python3
PYPATH := PYTHONPATH=src:backend

install: ## تثبيت الحزمة الأساسية + تبعيات الخلفية والاختبار
	$(PYTHON) -m pip install -e ".[backend,dev]"
	cd frontend && npm install

test: ## كل اختبارات Python (النواة + الوحدات + الأمن + التكامل دون خدمات حية)
	$(PYPATH) $(PYTHON) -m unittest discover -s tests -t . 2>/dev/null || $(PYPATH) $(PYTHON) -m unittest discover -s tests
	$(PYPATH) $(PYTHON) -m unittest discover -s tests.unit -t .
	$(PYPATH) $(PYTHON) -m unittest discover -s tests.security -t .

test-backend:
	$(PYPATH) $(PYTHON) -m unittest discover -s tests.unit -t .
	$(PYPATH) $(PYTHON) -m unittest discover -s tests.integration -t .

lint:
	$(PYPATH) $(PYTHON) -m compileall -q src backend tests/unit tests/security tests/integration scripts
	$(PYTHON) scripts/check_module_boundaries.py

api:
	$(PYPATH) $(PYTHON) -m uvicorn app.main:app --reload --port 8000

web:
	cd frontend && npm run dev

seed:
	$(PYPATH) $(PYTHON) scripts/seed_test_data.py

check-boundaries:
	$(PYTHON) scripts/check_module_boundaries.py

check-migrations:
	$(PYTHON) scripts/check_migrations.py

openapi:
	$(PYPATH) $(PYTHON) scripts/export_openapi.py

quality: test check-boundaries check-migrations lint ## بوابات الجودة الكاملة

compose-up:
	docker compose up --build

compose-down:
	docker compose down
