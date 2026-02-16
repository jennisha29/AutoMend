import json
from pathlib import Path

INP = Path("data/processed/the_stack_iac/the_stack_iac_clean.jsonl")

REQUIRED = {"id", "repo_name", "repo_path", "ext", "file_type", "signals", "content"}

def main():
    bad = 0
    total = 0

    for line in INP.read_text(encoding="utf-8").splitlines():
        total += 1
        row = json.loads(line)

        missing = REQUIRED - row.keys()
        if missing:
            bad += 1
            print(f"❌ Missing {missing} in record {row.get('id')}")

        if not isinstance(row.get("signals"), dict):
            bad += 1
            print(f"❌ signals not dict in record {row.get('id')}")

    if bad == 0:
        print(f"✅ Schema validation passed ({total} records)")
    else:
        raise SystemExit(f"Schema validation failed: {bad} issues across {total} records")

if __name__ == "__main__":
    main()