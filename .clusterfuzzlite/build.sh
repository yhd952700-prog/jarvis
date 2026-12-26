#!/bin/bash -eu
# ClusterFuzzLite build: compile the Atheris fuzz target. No package
# install step: the redaction target is standard-library only and inserts
# the repo root on sys.path itself (fuzz/fuzz_redaction.py), so an
# unpinned local install would add supply-chain surface for
# nothing (Scorecard PinnedDependencies).
cd "$SRC/jarvis"
compile_python_fuzzer fuzz/fuzz_redaction.py
