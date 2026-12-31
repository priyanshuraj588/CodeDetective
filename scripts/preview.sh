#!/bin/bash
# Single-worker preview with separate storage. Opt in to Docker independently.
set -eu
cd "$(dirname "$0")/.."
export CD_PORT=8010 CD_DATA=data/completion-demo
export CD_APPROVED='["examples/buggy-demo-repository"]'
export CD_SANDBOX_ENABLED="${CD_SANDBOX_ENABLED:-false}"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
if [[ -x .venv-semantic/bin/uvicorn && -f data/minilm/model.safetensors ]] &&
   (cd data/minilm && sha256sum --check --quiet ../../scripts/manifests/minilm.sha256) &&
   .venv-semantic/bin/python -c 'import importlib.util as u; raise SystemExit(not all(u.find_spec(n) for n in ("sentence_transformers","faiss","torch")))'; then
    export CD_EMBEDDINGS=data/minilm
    export CD_RUNTIME=.venv-semantic
fi
exec ./scripts/run.sh
