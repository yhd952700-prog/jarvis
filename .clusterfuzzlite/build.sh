#!/bin/bash -eu
# ClusterFuzzLite build: install the package without its runtime
# dependencies (the redaction target is standard-library only), then
# compile the Atheris fuzz target.
cd "$SRC/jarvis"
pip3 install --no-deps .
compile_python_fuzzer fuzz/fuzz_redaction.py
