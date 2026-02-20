from pathlib import Path

from explain_my_code.config import AppConfig
from explain_my_code.scanner import scan_repository


def test_scanner_indexes_source_file(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text(
        "class Service:\n    pass\n\ndef run_app():\n    return 1\n", encoding="utf-8"
    )
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "lib.js").write_text("function x() {}", encoding="utf-8")

    docs, stats = scan_repository(tmp_path, AppConfig())
    assert stats.indexed == 1
    assert docs[0].path == "src/app.py"
    assert "run_app" in docs[0].symbols

