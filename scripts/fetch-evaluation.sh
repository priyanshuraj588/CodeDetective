#!/bin/bash
# Only downloads the three public source archives. evaluate.py verifies before reading.
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p data/evaluation
for snapshot in \
    psf/requests:0fca71bdcd141a5651a74a4863fe179926783896 \
    psf/requests:0b401c76b6e80a4eecf3c690085b2553f6e261ca \
    pallets/flask:514fc6b3e8402e4c646d5284e97a4f0ab50a7c4b
do
    target="data/evaluation/${snapshot#*:}.tar.gz"
    if [[ ! -e "$target" ]]; then
        curl --fail --location --proto '=https' --max-filesize 10000000 --max-time 300 \
            "https://codeload.github.com/${snapshot%:*}/tar.gz/${snapshot#*:}" -o "$target.part"
        mv -n "$target.part" "$target"
    fi
done
