import re
import json
import logging
from pathlib import Path
from hashlib import sha1

RAW_PATH = Path("data/raw/the_stack_iac/the_stack_dedup_iac_30.jsonl")
OUT_DIR = Path("data/processed/the_stack_iac")
OUT_DIR.mkdir(parents=True, exist_ok=True)

LOG_DIR = Path("logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("preprocess_stack_iac")
logger.setLevel(logging.INFO)
fh = logging.FileHandler(LOG_DIR / "preprocess_stack_iac.log")
fh.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s"))
logger.addHandler(fh)

# --- Redaction patterns (basic but solid) ---
SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(?i)secret_key\s*[:=]\s*['\"][^'\"]+['\"]"), "secret_key: [REDACTED]"),
    (re.compile(r"(?i)token\s*[:=]\s*['\"][^'\"]+['\"]"), "token: [REDACTED]"),
    (re.compile(r"(?i)password\s*[:=]\s*['\"][^'\"]+['\"]"), "password: [REDACTED]"),
    (re.compile(r"(?i)api[_-]?key\s*[:=]\s*['\"][^'\"]+['\"]"), "api_key: [REDACTED]"),
]

# --- Signal extractors ---
SIGNAL_PATTERNS = {
    "gpu_key": re.compile(r"nvidia\.com/gpu", re.IGNORECASE),
    "resources_block": re.compile(r"\bresources\s*:", re.IGNORECASE),
    "limits_block": re.compile(r"\blimits\s*:", re.IGNORECASE),
    "requests_block": re.compile(r"\brequests\s*:", re.IGNORECASE),
    "replicas": re.compile(r"\breplicas\s*:\s*\d+", re.IGNORECASE),
    "kserve": re.compile(r"\bInferenceService\b|\bkserve\b", re.IGNORECASE),
    "seldon": re.compile(r"\bSeldonDeployment\b|\bseldon\b", re.IGNORECASE),
    "helm": re.compile(r"\bChart\.yaml\b|\bvalues\.yaml\b|\bhelm\b", re.IGNORECASE),
}

def redact(text: str) -> str:
    if not text:
        return ""
    out = text
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out

def classify(repo_path: str, content: str) -> str:
    p = (repo_path or "").lower()
    c = (content or "").lower()

    if "kustomization.yaml" in p:
        return "kustomize"
    if "chart.yaml" in p or "values.yaml" in p:
        return "helm"
    if "inferenceservice" in c or "kserve" in c:
        return "kserve"
    if "seldondeployment" in c or "seldon" in c:
        return "seldon"
    if "apiVersion" in c and "kind:" in c:
        return "kubernetes"
    return "yaml_misc"

def extract_signals(content: str) -> dict:
    signals = {}
    for k, pat in SIGNAL_PATTERNS.items():
        signals[k] = bool(pat.search(content or ""))
    return signals

def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # remove huge trailing spaces
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return text.strip()

def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    out_path = OUT_DIR / "the_stack_iac_clean.jsonl"
    count = 0

    with RAW_PATH.open("r", encoding="utf-8") as f_in, out_path.open("w", encoding="utf-8") as f_out:
        for line in f_in:
            row = json.loads(line)

            repo_name = row.get("repo_name")
            repo_path = row.get("repo_path")
            content = row.get("content", "")

            clean = normalize_whitespace(redact(content))
            file_type = classify(repo_path, clean)
            signals = extract_signals(clean)

            rid = sha1(f"{repo_name}|{repo_path}|{row.get('size')}".encode("utf-8")).hexdigest()[:12]

            record = {
                "id": rid,
                "repo_name": repo_name,
                "repo_path": repo_path,
                "ext": row.get("ext"),
                "file_type": file_type,
                "signals": signals,
                "is_ml_infra": row.get("is_ml_infra", False),
                "content": clean,
            }

            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1

    logger.info(f"Processed {count} records → {out_path}")
    print(f"Preprocessed {count} records → {out_path}")

if __name__ == "__main__":
    main()