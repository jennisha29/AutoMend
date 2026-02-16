import json
from pathlib import Path

RAW = Path("data/raw/the_stack_iac/the_stack_dedup_iac_30.jsonl")
PROC = Path("data/processed/the_stack_iac/the_stack_iac_clean.jsonl")

REQUIRED = {"id", "repo_name", "repo_path", "ext", "file_type", "signals", "content"}


def _read_jsonl(p: Path):
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_raw_exists_and_has_data():
    assert RAW.exists(), "Raw dataset file missing"
    rows = _read_jsonl(RAW)
    assert len(rows) > 0, "Raw dataset is empty"


def test_processed_exists_and_has_30_records():
    assert PROC.exists(), "Processed dataset file missing"
    rows = _read_jsonl(PROC)
    assert len(rows) == 30, f"Expected 30 processed records, got {len(rows)}"


def test_processed_required_fields():
    rows = _read_jsonl(PROC)
    for r in rows:
        missing = REQUIRED - r.keys()
        assert not missing, f"Missing fields {missing} in record id={r.get('id')}"


def test_signals_is_dict_for_all_rows():
    rows = _read_jsonl(PROC)
    for r in rows:
        assert isinstance(r["signals"], dict), f"signals not dict for id={r.get('id')}"


def test_content_not_blank():
    rows = _read_jsonl(PROC)
    for r in rows:
        assert isinstance(r["content"], str)
        assert r["content"].strip(), f"Blank content for id={r.get('id')}"