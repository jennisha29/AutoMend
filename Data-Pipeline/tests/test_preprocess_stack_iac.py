import json
from pathlib import Path

OUT = Path("data/processed/the_stack_iac/the_stack_iac_clean.jsonl")

def test_output_exists():
    assert OUT.exists(), "Processed output file missing"

def test_output_has_30_records():
    lines = OUT.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 30, f"Expected 30 records, got {len(lines)}"

def test_required_fields_present():
    lines = OUT.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])

    required = ["id", "repo_name", "repo_path", "ext", "file_type", "signals", "content"]
    for k in required:
        assert k in row, f"Missing field: {k}"

def test_signals_is_dict():
    lines = OUT.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    assert isinstance(row["signals"], dict)

def test_content_non_empty():
    lines = OUT.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    assert isinstance(row["content"], str)
    assert len(row["content"].strip()) > 0