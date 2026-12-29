.PHONY: check
core.dylib: core.blood package.blood
	blood build portly --emit cdylib -o core.dylib

check: core.dylib
	blood check
	blood test
	python3 test_cli.py
