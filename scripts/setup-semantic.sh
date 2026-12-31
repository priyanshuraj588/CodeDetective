#!/bin/bash
# Explicit opt-in, Debian x86-64, CPython 3.13. Never invoked by startup.
set -eu
cd "$(dirname "$0")/.."
umask 077
python3 -m venv .venv-semantic
pip=.venv-semantic/bin/pip
"$pip" install --only-binary=:all: -r requirements-dev.txt
"$pip" install --only-binary=:all: --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.16.0+cpu'
"$pip" install --only-binary=:all: -r requirements-semantic.txt -c requirements.txt
"$pip" check
mkdir -p data/minilm
manifest="$PWD/scripts/manifests/minilm.sha256"
cd data/minilm
url=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
while read -r checksum file; do
    if [[ ! -e "$file" ]]; then
        mkdir -p "$(dirname "$file")"
        curl --fail --location --proto '=https' --max-filesize 95000000 --max-time 1800 \
            "$url/$file" -o "$file.part"
        printf '%s  %s\n' "$checksum" "$file.part" | sha256sum --check
        mv -n "$file.part" "$file"
    fi
done < "$manifest"
sha256sum --check "$manifest"
