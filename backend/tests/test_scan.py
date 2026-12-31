from backend.app.ingestion.file_scanner import scan
from backend.app.ingestion.indexer import analyze


def test_filter(tmp_path):
    for f in ["ok.py", "secret.py", "ignored.py"]:
        (tmp_path / f).write_text("import os")
    (tmp_path / "link.py").symlink_to(tmp_path / "ok.py")
    (tmp_path / ".gitignore").write_text("ignored.py")
    assert scan(tmp_path, False, None, print) == {"ok.py": "import os"}
    assert analyze("ok.py", "import os")["lint"][0]["code"] == "F401"
