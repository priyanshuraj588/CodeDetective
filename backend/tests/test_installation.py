"""Keep platform locks synchronized with human-readable dependency pins."""

import re
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("name", "files"),
    [
        ("core", ["requirements.txt", "requirements-dev.txt"]),
        ("semantic", ["requirements-semantic.txt"]),
    ],
)
def test_wheel_lock(name, files):
    expected = {
        line for file in files for line in Path(file).read_text().splitlines() if "==" in line
    }
    actual = set()
    for line in Path(f"scripts/manifests/{name}.lock").read_text().splitlines():
        pin, *hashes = line.split(" --hash=sha256:")
        assert hashes and all(re.fullmatch("[a-f0-9]{64}", h) for h in hashes)
        if pin.startswith("torch @ "):
            match = re.fullmatch(
                r"torch @ https://download\.pytorch\.org/whl/cpu/torch-([0-9.]+)%2Bcpu-cp313-cp313-manylinux_2_28_x86_64\.whl",
                pin,
            )
            assert match
            pin = f"torch=={match[1]}+cpu"
        actual.add(pin)
    assert actual == expected
