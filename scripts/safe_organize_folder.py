#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
import struct
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image
except Exception:
    Image = None


UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


SOURCE_EXTS = {".psd", ".psb", ".ai", ".indd", ".fig", ".sketch", ".xd", ".afdesign"}
EXPORT_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".pdf", ".gif", ".mp4", ".mov"}
REFERENCE_EXTS = {".heic", ".webp", ".svg"}
DOC_EXTS = {".txt", ".md", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".csv", ".tsv"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def safe_segment(text: str) -> str:
    text = nfc(text).strip().replace("/", "_")
    return text or "_unnamed"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def psd_dimensions(path: Path) -> tuple[int | None, int | None]:
    try:
        with path.open("rb") as f:
            header = f.read(26)
        if len(header) < 26 or header[:4] != b"8BPS":
            return None, None
        height = struct.unpack(">I", header[14:18])[0]
        width = struct.unpack(">I", header[18:22])[0]
        return width, height
    except Exception:
        return None, None


def image_dimensions(path: Path) -> tuple[int | None, int | None]:
    if path.suffix.lower() in {".psd", ".psb"}:
        return psd_dimensions(path)
    if Image is None:
        return None, None
    try:
        with Image.open(path) as image:
            return image.size
    except Exception:
        return None, None


def classify(path: Path) -> tuple[str, str, str]:
    stem = nfc(path.stem)
    lowered = stem.lower()
    ext = path.suffix.lower()

    if UUID_RE.match(stem) or lowered.startswith(("screen shot", "screenshot", "untitled", "제목 없음")):
        return "99_archive_check_needed/ambiguous_names", "check_needed", "ambiguous_name"

    if any(word in stem for word in ["목업", "mockup", "착용", "적용"]):
        return "03_mockups_applications", "likely", "mockup_or_application"

    if any(word in stem for word in ["최종", "final", "제출", "submission", "완성"]):
        return "02_exports_final_candidates/final_named", "likely", "final_candidate"

    if any(word in stem for word in ["레퍼런스", "reference", "참고", "소스", "motif"]):
        return "04_references_inputs", "likely", "reference_or_input"

    if ext in SOURCE_EXTS:
        return "01_source_working_files", "certain", "working_source"

    if ext in EXPORT_EXTS:
        return "02_exports_final_candidates/exports", "likely", "export"

    if ext in REFERENCE_EXTS:
        return "04_references_inputs", "likely", "reference_or_input"

    if ext in DOC_EXTS:
        return "00_project_overview/project_documents", "likely", "project_document"

    return "99_archive_check_needed/unclassified", "check_needed", "unclassified"


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for i in range(2, 10_000):
        candidate = path.with_name(f"{path.stem}__copy{i}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not create unique target path for {path}")


def write_readme(dest: Path, project_name: str, rows: list[dict[str, str]], duplicates: dict[str, list[str]]) -> None:
    categories = Counter(row["category"] for row in rows)
    roles = Counter(row["role"] for row in rows)
    exts = Counter(row["extension"] or "[no extension]" for row in rows)
    lines = [
        f"# {project_name} Dotori Organization",
        "",
        "## Safety",
        "",
        "- The source folder was not moved, renamed, edited, or deleted.",
        "- Files in this folder are copied organization outputs.",
        "- Ambiguous files were kept conservatively instead of being forced into a final category.",
        "",
        "## Summary",
        "",
        f"- Source files copied: {len(rows)}",
        f"- Duplicate hash groups: {len(duplicates)}",
        f"- Extensions: {', '.join(f'{ext} {count}' for ext, count in sorted(exts.items()))}",
        "",
        "## Category Counts",
        "",
    ]
    for category, count in sorted(categories.items()):
        lines.append(f"- {category}: {count}")
    lines.extend(["", "## Role Counts", ""])
    for role, count in sorted(roles.items()):
        lines.append(f"- {role}: {count}")
    lines.extend(
        [
            "",
            "## Review Notes",
            "",
            "- Review `99_archive_check_needed/` before treating the organization as final.",
            "- Review files marked `final_candidate` in `file_manifest.tsv`; the script cannot know which file was actually submitted.",
            "- Exact duplicates are reported but not removed.",
        ]
    )
    (dest / "00_project_overview" / "README_정리기준.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def organize(source: Path, dest: Path, project_name: str) -> None:
    if not source.is_dir():
        raise SystemExit(f"Source folder does not exist: {source}")
    if dest.exists():
        raise SystemExit(f"Destination already exists; choose a new path: {dest}")

    (dest / "00_project_overview").mkdir(parents=True)
    files = sorted([p for p in source.rglob("*") if p.is_file()], key=lambda p: nfc(str(p.relative_to(source))))
    rows: list[dict[str, str]] = []
    hashes: dict[str, list[str]] = defaultdict(list)

    for src in files:
        rel_dir, confidence, role = classify(src)
        target_dir = dest / rel_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target = unique_path(target_dir / nfc(src.name))
        shutil.copy2(src, target)

        stat = src.stat()
        digest = sha256(src)
        hashes[digest].append(nfc(str(src.relative_to(source))))
        width, height = image_dimensions(src)

        rows.append(
            {
                "source_relative_path": nfc(str(src.relative_to(source))),
                "target_relative_path": nfc(str(target.relative_to(dest))),
                "extension": src.suffix.lower(),
                "size_mb": f"{stat.st_size / 1024 / 1024:.3f}",
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                "sha256": digest,
                "width": "" if width is None else str(width),
                "height": "" if height is None else str(height),
                "category": rel_dir.split("/", 1)[0],
                "role": role,
                "confidence": confidence,
            }
        )

    duplicates = {digest: names for digest, names in hashes.items() if len(names) > 1}

    manifest_path = dest / "00_project_overview" / "file_manifest.tsv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [], delimiter="\t")
        if rows:
            writer.writeheader()
            writer.writerows(rows)

    duplicate_path = dest / "00_project_overview" / "duplicate_report.tsv"
    with duplicate_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["sha256", "source_relative_paths"])
        for digest, names in sorted(duplicates.items()):
            writer.writerow([digest, " | ".join(names)])

    write_readme(dest, project_name, rows, duplicates)

    copied_hashes = {
        sha256(path)
        for path in dest.rglob("*")
        if path.is_file() and path.name not in {"README_정리기준.md", "file_manifest.tsv", "duplicate_report.tsv"}
    }
    missing = set(hashes) - copied_hashes

    print(f"source_files={len(files)}")
    print(f"copied_source_files={len(rows)}")
    print(f"documentation_files=3")
    print(f"missing_hashes={len(missing)}")
    print(f"duplicate_groups={len(duplicates)}")
    print(f"dest={dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely copy-organize a creative project folder.")
    parser.add_argument("--source", required=True, type=Path, help="Source folder to inspect read-only")
    parser.add_argument("--dest", required=True, type=Path, help="New destination folder to create")
    parser.add_argument("--project-name", default="Project", help="Project name for README output")
    args = parser.parse_args()
    organize(args.source.expanduser().resolve(), args.dest.expanduser().resolve(), args.project_name)


if __name__ == "__main__":
    main()
