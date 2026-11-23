"""Pointer only. The research record is the Markdown under research/.

This file does not rebuild dossiers and does not read or write the GenomIQ
knowledge base.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    dossiers = sorted((ROOT / "dossiers").glob("*.md"))
    print(f"dossiers: {len(dossiers)}")
    print("start at research/README.md")


if __name__ == "__main__":
    main()
