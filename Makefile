fmt:
	python3 -m compileall .

test:
	python3 tests/test_smoke.py
