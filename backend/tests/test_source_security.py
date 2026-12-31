import ast

import pytest

from backend.app.ingestion.file_scanner import NoEligibleFiles, scan
from backend.app.ingestion.source_security import MARKER, sanitize_source


def test_code_is_not_free_text():
    body = """class Token:
    def parse_token(self, text):
        token = text.strip()
        password = get_password()
        api_key = os.getenv("API_KEY")
        secret = config["SECRET"]
        return config.get("token", token)
"""
    assert sanitize_source(body) == body


@pytest.mark.parametrize(
    "source",
    [
        'password: str = "fixtureOnly"',
        'cfg["api_key"] = "fixtureOnly"',
        'x = {"accessToken": "fixtureOnly"}',
        'login(password="fixtureOnly")',
        'x = os.getenv("API_KEY", "fixtureOnly")',
        'token = """fixtureOnly\nfixtureOnly"""',
        'def login(*, password="fixtureOnly"): pass',
        'x, token = 42, b"fixtureOnly"',
        'π = 1; self.client_secret = "fixtureOnly".strip()',
        'value = "ghp_" "fixtureOnly123456"',
        "# password=fixtureOnly",
        '"""Documentation\napi_key: fixtureOnly\n"""',
    ],
)
def test_only_safe_structure_survives(source):
    raw = source + "\ndef useful(): return 1\n"
    clean = sanitize_source(raw)
    assert MARKER in clean and "fixtureOnly" not in clean
    assert sanitize_source(clean) == clean
    assert ast.parse(clean).body[-1].lineno == ast.parse(raw).body[-1].lineno


def test_exclusions_have_safe_diagnostics(tmp_path):
    (tmp_path / "broken.py").write_text('token = "fixtureOnly')
    (tmp_path / "pem.py").write_text("# -----BEGIN PRIVATE KEY-----\n# fixtureOnly")
    with pytest.raises(NoEligibleFiles) as exc:
        scan(tmp_path, False, None, print)
    notes = exc.value.diagnostics
    assert {n["path"] for n in notes} == {"broken.py", "pem.py"}
    assert "fixtureOnly" not in str(notes)
