#!/usr/bin/env python3
"""
resolve_latest_ragic.py
Automatically resolves the authoritative latest .ragic package in any Ragic repository.

Supports 4 Resolution Strategies (Fail-Safe & Cross-Project Compatible):
1. Release Manifests: Scans releases/<version>/manifest*.json for monotonic active tip.
2. Canonical Package: Resolves packages/current.ragic (promoted online baseline).
3. Standalone Scan: Automatically scans workspace (releases/, packages/, exports/, backups/, root)
   for *.ragic files, sorting by embedded version string or modification timestamp.
4. Direct Path: Direct file argument inspection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional


def version_key(val: str) -> tuple[int, ...]:
    cleaned = val.strip().lstrip("v").replace("_", ".")
    parts = []
    for p in cleaned.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def extract_version_from_filename(filename: str) -> Optional[tuple[int, ...]]:
    match = re.search(r"v(\d+(?:[\._]\d+)*)", filename, re.IGNORECASE)
    if match:
        return version_key(match.group(1))
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def find_project_root(start_dir: Optional[Path] = None) -> Path:
    cur = (start_dir or Path.cwd()).resolve()
    while cur != cur.parent:
        if (
            (cur / "releases").is_dir()
            or (cur / "packages").is_dir()
            or (cur / "AGENTS.md").is_file()
            or any(cur.glob("*.ragic"))
        ):
            return cur
        cur = cur.parent
    return Path.cwd().resolve()


def resolve_from_manifests(project_dir: Path) -> Optional[dict[str, Any]]:
    releases_dir = project_dir / "releases"
    if not releases_dir.is_dir():
        return None

    manifest_files = list(releases_dir.glob("*/manifest*.json"))
    if not manifest_files:
        return None

    manifests = []
    for mf in manifest_files:
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
            manifests.append((mf, data))
        except Exception:
            continue

    active = [
        (mf, d)
        for mf, d in manifests
        if d.get("status") != "SUPERSEDED" and not d.get("superseded_by")
    ]
    if not active:
        return None

    max_ver = max(version_key(d.get("version", "v0")) for _, d in active)
    candidates = [
        (mf, d) for mf, d in active if version_key(d.get("version", "v0")) == max_ver
    ]
    if not candidates:
        return None

    manifest_path, manifest = candidates[0]
    package_file = manifest.get("package_file")
    package_sha256 = manifest.get("package_sha256")

    if not package_file:
        ragic_files = list(manifest_path.parent.glob("*.ragic"))
        if len(ragic_files) == 1:
            package_path = ragic_files[0]
        else:
            return None
    else:
        package_path = manifest_path.parent / package_file

    if not package_path.is_file():
        return None

    actual_sha = sha256_file(package_path)
    return {
        "strategy": "manifest_active_tip",
        "type": "active_tip",
        "version": manifest.get("version"),
        "base_version": manifest.get("base_version"),
        "status": manifest.get("status"),
        "package_path": str(package_path),
        "manifest_path": str(manifest_path),
        "package_sha256": actual_sha,
        "expected_sha256": package_sha256,
        "sha_matched": (actual_sha == package_sha256) if package_sha256 else True,
        "summary": manifest.get("summary", ""),
        "created_at": manifest.get("created_at", ""),
    }


def resolve_canonical(project_dir: Path) -> Optional[dict[str, Any]]:
    current_path = project_dir / "packages" / "current.ragic"
    if not current_path.is_file():
        return None

    current_sha = sha256_file(current_path)
    matched_version = None
    releases_dir = project_dir / "releases"
    if releases_dir.is_dir():
        for mf in releases_dir.glob("*/manifest*.json"):
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                if data.get("package_sha256") == current_sha:
                    matched_version = data.get("version")
                    break
            except Exception:
                continue

    return {
        "strategy": "canonical_baseline",
        "type": "canonical",
        "version": matched_version or "canonical",
        "package_path": str(current_path),
        "package_sha256": current_sha,
        "matched_version": matched_version,
        "description": "Currently imported and user-accepted production canonical",
    }


def resolve_standalone_scan(project_dir: Path) -> Optional[dict[str, Any]]:
    """Fallback: scans common directories for any .ragic files."""
    search_dirs = [
        project_dir / "releases",
        project_dir / "packages",
        project_dir / "exports",
        project_dir / "backups",
        project_dir,
    ]

    all_ragics: list[Path] = []
    seen = set()
    for sdir in search_dirs:
        if sdir.is_dir():
            for rf in sdir.rglob("*.ragic"):
                if rf.is_file() and rf.resolve() not in seen:
                    # Ignore .scratch or temporary build candidates
                    if ".scratch" in rf.parts or "tmp" in rf.parts:
                        continue
                    seen.add(rf.resolve())
                    all_ragics.append(rf)

    if not all_ragics:
        return None

    # Check if any have version tags in filename
    versioned = []
    for rf in all_ragics:
        v_key = extract_version_from_filename(rf.name)
        if v_key:
            versioned.append((v_key, rf))

    if versioned:
        versioned.sort(key=lambda x: x[0], reverse=True)
        chosen = versioned[0][1]
        v_str = f"v{'.'.join(str(p) for p in versioned[0][0])}"
    else:
        # Fallback to newest mtime
        all_ragics.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        chosen = all_ragics[0]
        v_str = "unversioned"

    actual_sha = sha256_file(chosen)
    return {
        "strategy": "standalone_scan",
        "type": "discovered_package",
        "version": v_str,
        "base_version": None,
        "status": "DISCOVERED",
        "package_path": str(chosen),
        "manifest_path": None,
        "package_sha256": actual_sha,
        "expected_sha256": actual_sha,
        "sha_matched": True,
        "summary": f"Discovered .ragic package: {chosen.name}",
        "created_at": None,
    }


def resolve_latest(
    project_dir: Path, mode: str = "tip"
) -> tuple[Optional[dict[str, Any]], Optional[dict[str, Any]]]:
    tip_res = resolve_from_manifests(project_dir)
    can_res = resolve_canonical(project_dir)

    if not tip_res:
        # If no manifest tip found, try standalone scan
        scan_res = resolve_standalone_scan(project_dir)
        if scan_res:
            tip_res = scan_res

    if mode == "canonical":
        return None, can_res or tip_res
    elif mode == "both":
        return tip_res, can_res
    else:
        return tip_res or can_res, None


def main():
    parser = argparse.ArgumentParser(
        description="Resolve the latest .ragic package in any repository."
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Optional explicit path to a .ragic file or project directory",
    )
    parser.add_argument(
        "--project-dir",
        type=str,
        default=None,
        help="Path to project root (default: auto-detect)",
    )
    parser.add_argument(
        "--mode",
        choices=["tip", "canonical", "both"],
        default="tip",
        help="Resolution mode: 'tip' (default), 'canonical', or 'both'",
    )
    parser.add_argument(
        "--path-only",
        action="store_true",
        help="Print only the absolute path to the .ragic file",
    )
    parser.add_argument(
        "--json", action="store_true", help="Output result as JSON"
    )

    args = parser.parse_args()

    # If explicit .ragic file is given as argument
    if args.target and args.target.endswith(".ragic"):
        p = Path(args.target).resolve()
        if not p.is_file():
            print(f"Error: Specified file not found: {p}", file=sys.stderr)
            sys.exit(1)
        res = {
            "strategy": "explicit_file",
            "type": "specified_package",
            "version": (
                extract_version_from_filename(p.name) and p.name
            )
            or "manual",
            "package_path": str(p),
            "package_sha256": sha256_file(p),
        }
        if args.path_only:
            print(res["package_path"])
        elif args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"📦 Specified Package: {res['package_path']}")
            print(f"  SHA-256: {res['package_sha256']}")
        return

    start_dir = Path(args.target) if args.target else Path(args.project_dir) if args.project_dir else None
    project_dir = find_project_root(start_dir)

    tip_res, can_res = resolve_latest(project_dir, mode=args.mode)

    if args.mode == "both":
        combined = {"active_tip": tip_res, "canonical": can_res}
        if args.json:
            print(json.dumps(combined, indent=2, ensure_ascii=False))
            return
        print("==================================================")
        if tip_res:
            print(
                f"🚀 Active / Latest Package [{tip_res.get('strategy', 'unknown')}]:"
            )
            print(f"  Version: {tip_res.get('version')}")
            print(f"  Path:    {tip_res.get('package_path')}")
            print(f"  SHA-256: {tip_res.get('package_sha256')}")
        else:
            print("🚀 Active / Latest Package: None found")
        print("--------------------------------------------------")
        if can_res:
            print(
                f"📦 Canonical Baseline [{can_res.get('strategy', 'unknown')}]:"
            )
            print(f"  Version: {can_res.get('matched_version') or 'canonical'}")
            print(f"  Path:    {can_res.get('package_path')}")
            print(f"  SHA-256: {can_res.get('package_sha256')}")
        else:
            print("📦 Canonical Baseline: None found")
        print("==================================================")
        return

    target_res = can_res if args.mode == "canonical" else tip_res
    if not target_res:
        print(
            f"Error: No .ragic package could be resolved in {project_dir}",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.path_only:
        print(target_res["package_path"])
        return

    if args.json:
        print(json.dumps(target_res, indent=2, ensure_ascii=False))
        return

    print(
        f"🎯 Resolved Package ({target_res.get('strategy', 'detected')}): {target_res.get('version')}"
    )
    print(f"  Path:    {target_res.get('package_path')}")
    print(f"  SHA-256: {target_res.get('package_sha256')}")
    if target_res.get("summary"):
        print(f"  Summary: {target_res.get('summary')}")


if __name__ == "__main__":
    main()
