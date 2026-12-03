"""Build the static evidence lab using only the repository's fictional policy corpus."""

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vaultwise.ingest import policy_sections  # noqa: E402


def build(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "style.css", "app.mjs", "search.mjs"):
        shutil.copyfile(ROOT / "src" / "vaultwise" / "static" / "evidence" / name, output / name)
    corpus = policy_sections(ROOT / "data" / "corpus")
    (output / "corpus.json").write_text(json.dumps(corpus, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "evidence-lab")
    build(parser.parse_args().output)
