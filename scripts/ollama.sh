#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
export HOME="$PWD/data" OLLAMA_MODELS="$PWD/data/models" OLLAMA_NO_CLOUD=1 CUDA_VISIBLE_DEVICES=-1 OLLAMA_NUM_PARALLEL=1 OLLAMA_HOST=127.0.0.1:11434
exec data/ollama/bin/ollama "${@:-serve}"
