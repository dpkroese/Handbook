import argparse
import os
import re
import sys
from pathlib import Path
from typing import Tuple

def build_pattern_for_subdir(subdir: str) -> re.Pattern:
    """
    Build a case-insensitive regex that matches:
        http://.../DirkKroese/montecarlohandbook/<subdir>
    or    https://.../DirkKroese/montecarlohandbook/<subdir>
    with optional 'www.' and any domain text before /DirkKroese/...

    We deliberately allow any domain before the path for robustness.
    """
    # Escape subdir literally
    sd = re.escape(subdir)
    pattern = rf"""
        (?i)                                   # case-insensitive
        \bhttps?://                            # http:// or https://
        (?:www\.)?                             # optional www.
        [^/"']*                                # any domain (no slashes or quotes)
        /DirkKroese/montecarlohandbook/{sd}    # fixed handbook path + this subdir
    """
    return re.compile(pattern, re.VERBOSE)

def rewrite_content(content: str, subdir: str) -> Tuple[str, int]:
    """
    Replace occurrences of the absolute handbook prefix for this subdir with '.'.
    Returns (new_content, num_replacements).
    """
    pat = build_pattern_for_subdir(subdir)
    # Replace the matched prefix with '.'
    new_content, n = pat.subn('.', content)
    return new_content, n

def process_file(file_path: Path, subdir: str, dry_run: bool, backup: bool) -> int:
    """
    Process a single HTML file; returns the number of replacements made.
    """
    try:
        original = file_path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        # Fallback if encoding issues arise
        original = file_path.read_text(encoding='utf-8', errors='replace')

    rewritten, count = rewrite_content(original, subdir)

    if count > 0:
        if dry_run:
            print(f"[DRY-RUN] {file_path}: {count} replacement(s)")
        else:
            if backup:
                bak = file_path.with_suffix(file_path.suffix + ".bak")
                if not bak.exists():
                    bak.write_text(original, encoding='utf-8')
            file_path.write_text(rewritten, encoding='utf-8')
            print(f"[UPDATED] {file_path}: {count} replacement(s)")
    else:
        print(f"[OK]      {file_path}: no changes")
    return count

def main():
    parser = argparse.ArgumentParser(
        description="Make handbook links local (./...) per subdirectory's index.html."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default="Handbook",
        help="Root directory containing handbook subdirectories (default: Handbook)"
    )
    parser.add_argument(
        "--all-html",
        action="store_true",
        help="Process all .html files in each subdirectory (not just index.html)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would change without writing files."
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Do not create .bak backups when writing changes."
    )

    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.exists() or not root.is_dir():
        print(f"Error: root directory not found: {root}", file=sys.stderr)
        sys.exit(1)

    total_files = 0
    total_changes = 0

    # Walk immediate and nested subdirectories (in case structure is deep)
    for dirpath, dirnames, filenames in os.walk(root):
        dirpath = Path(dirpath)
        # Skip the root itself if it has no HTML (we only want subfolders typically)
        subdir_name = dirpath.name
        if dirpath == root:
            continue

        # Identify target files
        candidates = []
        if args.all_html:
            candidates = [Path(dirpath, f) for f in filenames if f.lower().endswith(".html")]
        else:
            if "index.html" in filenames:
                candidates = [Path(dirpath, "index.html")]

        if not candidates:
            continue

        for file_path in candidates:
            total_files += 1
            changes = process_file(
                file_path=file_path,
                subdir=subdir_name,
                dry_run=args.dry_run,
                backup=not args.no_backup
            )
            total_changes += changes

    if args.dry_run:
        print(f"\n[DRY-RUN SUMMARY] Files scanned: {total_files}, total replacements: {total_changes}")
    else:
        print(f"\n[SUMMARY] Files processed: {total_files}, total replacements: {total_changes}")

if __name__ == "__main__":
    main()
