# scripts/download/stack_iac_sample.py
import os
import json
import logging
from pathlib import Path

from datasets import load_dataset

LOG_DIR = Path("logs")
OUT_DIR = Path("data/raw/the_stack_iac")
CACHE_DIR = Path(".hf_cache")

LOG_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("stack_iac_sample")
logger.setLevel(logging.INFO)
fh = logging.FileHandler(LOG_DIR / "stack_iac_sample.log")
fh.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s"))
logger.addHandler(fh)

DATASET = "bigcode/the-stack-dedup"
SPLIT = "train"
N_SAMPLES = 30

# ✅ Pull only IaC-ish folders instead of scanning random code
DATA_DIR_CANDIDATES = [
    "data/yaml",
    "data/yml",
    "data/hcl",
    "data/terraform",
    "data/toml",
    "data/json",
]

# keywords to tag “ML infra-ish” (optional)
KEYWORDS = (
    "kserve", "seldon", "inferenceservice", "seldondeployment",
    "nvidia.com/gpu", "kubeflow", "kubernetes", "helm",
    "resources:", "limits:", "requests:", "nodeSelector", "tolerations",
)

def is_ml_infra(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(k in t for k in KEYWORDS)

def try_load_stream(data_dir: str):
    logger.info(f"Trying data_dir={data_dir}")
    return load_dataset(
        DATASET,
        split=SPLIT,
        streaming=True,
        token=True,
        cache_dir=str(CACHE_DIR),
        data_dir=data_dir,
    )

def main():
    # network stability knobs
    os.environ.setdefault("HF_HUB_HTTP_TIMEOUT", "300")
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "300")
    os.environ.setdefault("HF_HUB_MAX_RETRIES", "10")

    ds = None
    used_dir = None

    for d in DATA_DIR_CANDIDATES:
        try:
            ds = try_load_stream(d)
            used_dir = d
            break
        except Exception as e:
            logger.warning(f"Failed data_dir={d}: {e}")

    if ds is None:
        print("❌ Could not load any IaC-like data_dir. Check logs/stack_iac_sample.log")
        return

    out_path = OUT_DIR / f"the_stack_dedup_iac_{N_SAMPLES}.jsonl"
    count = 0

    with out_path.open("w", encoding="utf-8") as f:
        for row in ds:
            content = row.get("content", "")

            # ✅ prefer the most useful repo-path field available
            repo_path = (
                row.get("max_stars_repo_path")
                or row.get("max_issues_repo_path")
                or row.get("max_forks_repo_path")
                or ""
            )

            row_out = {
                "ext": row.get("ext"),
                "lang": row.get("lang"),
                "repo_name": row.get("max_stars_repo_name") or row.get("max_issues_repo_name") or row.get("max_forks_repo_name"),
                "repo_path": repo_path,
                "licenses": row.get("max_stars_repo_licenses") or row.get("max_issues_repo_licenses") or row.get("max_forks_repo_licenses"),
                "size": row.get("size"),
                "is_ml_infra": is_ml_infra(content),
                "content": content,
            }

            f.write(json.dumps(row_out, ensure_ascii=False) + "\n")
            count += 1
            if count >= N_SAMPLES:
                break

    logger.info(f"✅ Used {used_dir}, saved {count} samples to {out_path}")
    print(f"✅ Used {used_dir}")
    print(f"✅ Saved {count} IaC samples → {out_path}")

if __name__ == "__main__":
    main()