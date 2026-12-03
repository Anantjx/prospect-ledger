.PHONY: verify test run offline
verify:
	python scripts/verify_no_cloud.py
	python scripts/audit_runtime.py
	pytest -q

test:
	pytest -q

run:
	uvicorn app.main:app --host 127.0.0.1 --port 8000

offline:
	python scripts/offline_acceptance.py
