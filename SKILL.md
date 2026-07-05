---
name: dotori-file-organizer
description: Safely organize messy design, illustration, portfolio, or creative project folders by analyzing files read-only, grouping sources/exports/mockups/reference files, creating a copied organized folder, and producing README plus manifest verification. Use when the user asks to clean up a project folder, sort design assets, preserve originals, identify final/source files, or use the Korean "도토리" file-organization workflow.
---

# Dotori File Organizer

## Core Promise

Organize creative project folders without damaging the original work. Always inspect first, classify conservatively, ask only high-impact questions, then create a separate copied organization with documentation and verification.

## Workflow

1. State the safety rule: inspect the source folder read-only; do not move, rename, delete, or edit source files.
2. Inventory the folder: file count, directory count, total size, extensions, modified dates, obvious duplicate hashes, image dimensions when practical.
3. Infer the project structure from names, extensions, dates, and visible metadata. Prefer project-specific grouping over generic extension buckets.
4. Classify every file with confidence:
   - `certain`: name and format clearly identify the role.
   - `likely`: role is plausible but not guaranteed.
   - `check_needed`: wrong classification could distort the project story.
5. Ask at most 3-5 questions, one at a time, only when the answer materially changes the organization. Typical questions:
   - Which file was actually submitted or delivered?
   - Are similarly named files versions of one asset or separate originals?
   - Are ambiguous photos/screenshots references, source material, or final exports?
6. Show a concise organization preview before copying when the classification is uncertain or user approval is expected.
7. Create a new organized copy outside the source folder. Preserve file metadata with `copy2` or equivalent.
8. Generate:
   - `00_project_overview/README_정리기준.md`
   - `00_project_overview/file_manifest.tsv`
   - `00_project_overview/duplicate_report.tsv`
9. Verify source coverage: unique source file count, copied source file count, missing hashes, duplicate groups, and documentation files.

## Default Folder Model

Adapt labels to the project, but this structure works well for visual design work:

```text
project_name_organized/
  00_project_overview/
  01_source_working_files/
  02_exports_final_candidates/
  03_mockups_applications/
  04_references_inputs/
  05_portfolio_ready/
  99_archive_check_needed/
```

For character, pattern, or illustration projects, prefer object-by-object sets:

```text
01_character_or_asset_sets/
  asset_name/
    01_source_files/
    02_silhouettes/
    03_footprints_or_details/
    04_anatomy_or_breakdowns/
    05_sketches/
    06_exports/
```

## Classification Heuristics

- Treat `.psd`, `.psb`, `.ai`, `.indd`, `.fig`, `.sketch`, and layered project formats as working/source files unless names indicate mockup templates or final boards.
- Treat `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.pdf`, `.mp4`, and similar files as exports or references depending on names and dates.
- Group files by meaningful repeated nouns in filenames before grouping by extension.
- Keep numbered variants together unless the user confirms they are separate assets.
- Put UUID-like filenames, temporary names, and unclear screenshots in `99_archive_check_needed` or a clearly labeled generated/reference bucket.
- Never delete duplicate files automatically. Report exact hash duplicates in `duplicate_report.tsv`.
- If a file can reasonably fit two places, copy it once to the conservative location and explain the ambiguity in README.
- Do not over-rename user files. Preserve original filenames in the copied structure.

## Script

Use `scripts/safe_organize_folder.py` when a deterministic first pass is useful. It inventories, copies, manifests, and verifies a folder without modifying the source.

Example:

```bash
python3 scripts/safe_organize_folder.py \
  --source /path/to/source-folder \
  --dest /path/to/project_organized \
  --project-name "Project Name"
```

The script is intentionally conservative and generic. For rich design projects, inspect its manifest and adjust classification logic or move copied files inside the destination as needed; never change the source folder.

## Final Report

Keep the user-facing report short:

- Organized copy path
- Original source file count
- Copied source file count
- Missing file/hash count
- Duplicate groups
- README and manifest paths
- Any folders that need human confirmation
