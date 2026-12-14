#!/usr/bin/env python3
"""Точковий пошук і витяг потрібних слайдів із PDF-лекцій (без читання всього файлу)."""
import re
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path("/home/vasia/projects/RGR_PA")
LECTURES = {
    "ta1": BASE_DIR / "TA1_2025 (2).pdf",
    "ta2": BASE_DIR / "TA2_2025 (2).pdf",
    "l56": BASE_DIR / "л56 (2).pdf",
}


def get_pages(pdf_path: Path) -> list[str]:
    res = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    pages = res.stdout.split("\x0c")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def search_lecture(key: str, pattern: str) -> list[tuple[int, str]]:
    pages = get_pages(LECTURES[key])
    rx = re.compile(pattern, re.IGNORECASE)
    hits = []
    for idx, text in enumerate(pages, 1):
        if rx.search(text):
            hits.append((idx, text))
    return hits


def dump_pages(key: str, page_nums: list[int]) -> None:
    pages = get_pages(LECTURES[key])
    for p in page_nums:
        if 1 <= p <= len(pages):
            print(f"===== {key.upper()} SLIDE {p}/{len(pages)} =====")
            print(pages[p - 1].strip())
            print()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: lecture_search.py <ta1|ta2|l56> <search:REGEX | dump:1,2,3-5>")
        sys.exit(1)
    lec = sys.argv[1].lower()
    cmd = sys.argv[2]
    if cmd.startswith("search:"):
        rx = cmd[len("search:"):]
        hits = search_lecture(lec, rx)
        print(f"Found {len(hits)} slides in {lec} matching /{rx}/i:")
        for pno, txt in hits:
            first = " | ".join(l.strip() for l in txt.splitlines() if l.strip())[:160]
            print(f"  slide {pno:3d}: {first}")
    elif cmd.startswith("dump:"):
        spec = cmd[len("dump:"):]
        nums: list[int] = []
        for part in spec.split(","):
            if "-" in part:
                a, b = map(int, part.split("-"))
                nums.extend(range(a, b + 1))
            else:
                nums.append(int(part))
        dump_pages(lec, nums)
    else:
        raise ValueError(f"Unknown command: {cmd}")
