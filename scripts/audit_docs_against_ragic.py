#!/usr/bin/env python3
"""
audit_docs_against_ragic.py
Zero-Hallucination Doc Linter (零腦補手冊稽核器)

Scans MDX documentation pages and verifies them against the authoritative Ragic Schema.
Prevents AI hallucinations, phantom fields (e.g. 規格容量, 計量單位 in PO),
and mismatched business constants before documentation is deployed.

Exit Code:
- 0: All docs passed zero-hallucination verification.
- 1: Phantom fields or critical structural inconsistencies detected.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional

# Try importing from sibling scripts
SCRIPT_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(SCRIPT_DIR))

try:
    from resolve_latest_ragic import resolve_latest, find_project_root
    from extract_ragic_schema import extract_from_ragic
except ImportError:
    pass


def clean_markdown_field_name(raw_name: str) -> str:
    """Strips Markdown bold, italic, code brackets, links, and whitespace."""
    s = raw_name.strip()
    # Remove markdown link [text](url) -> text
    s = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", s)
    # Remove bold/italic markers
    s = s.replace("**", "").replace("*", "").replace("`", "")
    # Remove HTML tags
    s = re.sub(r"<[^>]+>", "", s)
    # Strip colon, bullet points
    s = s.strip(":：- ")
    return s.strip()


def parse_mdx_tables(mdx_content: str) -> dict[str, list[str]]:
    """
    Parses table sections from an MDX document and extracts field names.
    Returns a dict with section names as keys and lists of cleaned field names as values.
    """
    sections: dict[str, list[str]] = {
        "header_required": [],
        "subtable_items": [],
        "readonly_or_system": [],
        "other_tables": [],
    }

    lines = mdx_content.splitlines()
    current_section = "other_tables"
    in_table = False
    table_header_parsed = False

    for line in lines:
        line_s = line.strip()
        # Detect section headings
        if line_s.startswith("#"):
            heading_lower = line_s.lower()
            if "核心必填" in line_s or "基本資料" in line_s or "單據基本" in line_s:
                current_section = "header_required"
            elif "商品明細" in line_s or "明細清單" in line_s or "subtable" in heading_lower:
                current_section = "subtable_items"
            elif "系統自動產生" in line_s or "唯讀" in line_s or "反向關聯" in line_s:
                current_section = "readonly_or_system"
            else:
                current_section = "other_tables"
            in_table = False
            table_header_parsed = False
            continue

        # Detect table rows
        if line_s.startswith("|") and line_s.endswith("|"):
            parts = [p.strip() for p in line_s[1:-1].split("|")]
            if not parts:
                continue

            # Check if separator row (e.g. | :--- | :--- |)
            if all(re.match(r"^:?-+:?$", p) for p in parts if p):
                table_header_parsed = True
                in_table = True
                continue

            # If this is header row
            if not table_header_parsed:
                continue

            # This is a data row
            if in_table and parts:
                field_name = clean_markdown_field_name(parts[0])
                if (
                    field_name
                    and field_name != "欄位名稱"
                    and not field_name.startswith("<")
                    and not field_name.endswith(">")
                ):
                    sections[current_section].append(field_name)
        else:
            in_table = False
            table_header_parsed = False

    return sections


def match_sheets_for_doc(
    doc_path: Path, doc_content: str, sheets: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Determines which Ragic Sheet(s) a documentation file corresponds to with high precision.
    Supports multi-sheet aggregation (e.g. reference dictionary pages covering reference/7 and reference/8).
    """
    lines = doc_content.splitlines()
    header_block = "\n".join(lines[:45])

    # Check for explicit path mentions in header (supports full path e.g. reference/7_Sheet7 and short path e.g. reference/7)
    explicit_sheets = []
    for s in sheets:
        mod_id = s.get("module_id", "")
        sheet_code = s.get("sheet_code", "")
        sheet_num = sheet_code.split("_")[0]
        full_path = f"{mod_id}/{sheet_code}"
        short_path = f"{mod_id}/{sheet_num}"

        patterns = [
            f"`{full_path}`",
            f"/{full_path}",
            f"`{short_path}`",
            f"/{short_path}",
            f"({short_path})",
            f"（{short_path}）",
        ]
        if any(p in header_block for p in patterns):
            if s not in explicit_sheets:
                explicit_sheets.append(s)

    if len(explicit_sheets) >= 2:
        return explicit_sheets

    # 1. Frontmatter title match
    title_match = re.search(r"^title:\s*(?:.*?[\.\s])?([^\(\n\r]+)", doc_content, re.MULTILINE)
    doc_title = title_match.group(1).strip() if title_match else ""

    sorted_by_len = sorted(sheets, key=lambda s: len(s.get("title", "")), reverse=True)
    if doc_title:
        for s in sorted_by_len:
            s_title = s.get("title", "").strip()
            if s_title and (s_title in doc_title or doc_title in s_title):
                return [s]

    # 2. Check "表單路徑" or "表單定位" line in the first 45 lines
    for line in lines[:45]:
        if "表單路徑" in line or "表單名稱" in line:
            for s in sorted_by_len:
                s_title = s.get("title", "").strip()
                if s_title and s_title in line:
                    return [s]

    return explicit_sheets


def audit_documentation(
    ragic_package_path: str,
    docs_dir: Path,
    strict: bool = True,
) -> tuple[int, list[dict[str, Any]]]:
    """
    Audits all MDX files against the Ragic Schema.
    Returns (error_count, report_items).
    """
    schema = extract_from_ragic(ragic_package_path)
    sheets = schema.get("sheets", [])

    mdx_files = sorted(list(docs_dir.rglob("*.mdx")))
    if not mdx_files:
        print(f"Warning: No .mdx files found in {docs_dir}", file=sys.stderr)
        return 0, []

    total_errors = 0
    report = []

    # Non-form overview files that are expected to not map directly to a single sheet
    skip_files = {
        "00-overview.mdx",
        "00b-scenario-data.mdx",
        "index.mdx",
        "15-dot-matrix-print.mdx",
        "17-picking-print.mdx",
        "23-accounting-excel-export.mdx",
    }

    for mdx_path in mdx_files:
        filename = mdx_path.name
        if filename in skip_files or "overview" in filename.lower():
            continue

        content = mdx_path.read_text(encoding="utf-8")
        matched_sheets = match_sheets_for_doc(mdx_path, content, sheets)

        if not matched_sheets:
            # If not matched, report as info
            report.append({
                "file": str(mdx_path.relative_to(docs_dir)),
                "sheet": None,
                "status": "SKIPPED_UNMATCHED",
                "phantom_fields": [],
                "warnings": [],
            })
            continue

        sheet_titles = [f"{s.get('title', '')} ({s.get('path', '')})" for s in matched_sheets]
        combined_title = ", ".join(sheet_titles)

        all_ragic_fields = {}
        header_ragic_fields = {}
        subtable_ragic_fields = {}

        for ms in matched_sheets:
            for f in ms.get("all_fields", []):
                all_ragic_fields[f["name"]] = f
            for f in ms.get("header_fields", []):
                header_ragic_fields[f["name"]] = f
            for st in ms.get("subtables", []):
                for f in st.get("fields", []):
                    subtable_ragic_fields[f["name"]] = f

        doc_tables = parse_mdx_tables(content)

        phantom_fields = []
        warnings = []

        # 1. Check all documented fields exist in the sheet
        all_doc_fields = []
        for sec_name, f_list in doc_tables.items():
            for fname in f_list:
                all_doc_fields.append((sec_name, fname))
                if fname not in all_ragic_fields:
                    # Check fuzzy match or aliases (e.g. P號/批號 vs 批號)
                    # Allowed only if one contains the other and length diff <= 3
                    found_alias = any(
                        (fname in rf or rf in fname) and abs(len(fname) - len(rf)) <= 3
                        for rf in all_ragic_fields
                    )
                    if not found_alias:
                        phantom_fields.append({
                            "field": fname,
                            "section": sec_name,
                        })

        # 2. Check subtable vs header placement
        for fname in doc_tables.get("subtable_items", []):
            if fname in header_ragic_fields and fname not in subtable_ragic_fields:
                warnings.append(f"欄位 '{fname}' 在 Ragic 為主表表頭欄位，但被列於商品明細清單中")

        for fname in doc_tables.get("header_required", []):
            if fname in subtable_ragic_fields and fname not in header_ragic_fields:
                warnings.append(f"欄位 '{fname}' 在 Ragic 為子表格明細欄位，但被列於核心必填欄位中")

        # 3. Check for specific common hallucinations
        known_hallucinations = ["規格容量", "採購箱數"]
        for kh in known_hallucinations:
            if kh in content and kh not in all_ragic_fields:
                # Double check if it was caught in tables
                if not any(p["field"] == kh for p in phantom_fields):
                    phantom_fields.append({
                        "field": kh,
                        "section": "body_text",
                    })

        status = "PASSED"
        if phantom_fields:
            status = "FAILED_HALLUCINATION"
            total_errors += len(phantom_fields)
        elif warnings:
            status = "WARNING"

        report.append({
            "file": str(mdx_path.relative_to(docs_dir)),
            "sheet": combined_title,
            "status": status,
            "phantom_fields": phantom_fields,
            "warnings": warnings,
            "doc_fields_count": len(all_doc_fields),
        })

    return total_errors, report


def print_report(total_errors: int, report: list[dict[str, Any]]):
    print("=" * 70)
    print("🔍 Ragic 操作手冊零腦補校驗報告 (Zero-Hallucination Doc Audit)")
    print("=" * 70)

    for item in report:
        status = item["status"]
        file_path = item["file"]
        sheet = item.get("sheet") or "未關聯單一表單 (通識/報表頁面)"

        if status == "PASSED":
            print(f"✅ [PASS] {file_path}")
            print(f"   對應表單: {sheet} | 驗證欄位數: {item.get('doc_fields_count', 0)}")
        elif status == "WARNING":
            print(f"⚠️  [WARN] {file_path}")
            print(f"   對應表單: {sheet}")
            for w in item.get("warnings", []):
                print(f"   - 結構警告: {w}")
        elif status == "FAILED_HALLUCINATION":
            print(f"❌ [FAIL] {file_path}")
            print(f"   對應表單: {sheet}")
            for p in item.get("phantom_fields", []):
                print(f"   🚨 偵測到 AI 腦補虛構欄位: '{p['field']}' (出現於: {p['section']})")
            for w in item.get("warnings", []):
                print(f"   - 結構警告: {w}")
        else:
            print(f"ℹ️  [SKIP] {file_path} ({sheet})")

    print("-" * 70)
    if total_errors > 0:
        print(f"💥 檢核失敗：共偵測到 {total_errors} 處 AI 虛構腦補欄位或嚴重不一致！")
        print("💡 請依照真實 Ragic NUI 欄位定義修正手冊內容，嚴禁憑空發明不存在之欄位。")
        print("=" * 70)
    else:
        print("🎉 恭喜！全站手冊 100% 通過零腦補校驗，所有欄位與結構均與 Ragic 完全對齊！")
        print("=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Audit MDX documentation against authoritative Ragic Schema for zero hallucinations."
    )
    parser.add_argument(
        "--ragic",
        "-r",
        type=str,
        default=None,
        help="Path to .ragic package file (default: auto-resolved latest tip)",
    )
    parser.add_argument(
        "--docs-dir",
        "-d",
        type=str,
        default="docs-site/src/content/docs",
        help="Path to MDX documentation directory (default: docs-site/src/content/docs)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output report in JSON format",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        default=True,
        help="Return exit code 1 on any phantom field (default: True)",
    )

    args = parser.parse_args()

    project_root = find_project_root()
    ragic_path = args.ragic
    if not ragic_path:
        tip_res, can_res = resolve_latest(project_root)
        target = tip_res or can_res
        if not target or not target.get("package_path"):
            print("Error: Could not resolve latest .ragic package automatically.", file=sys.stderr)
            sys.exit(1)
        ragic_path = target["package_path"]

    docs_dir = Path(args.docs_dir)
    if not docs_dir.is_absolute():
        docs_dir = project_root / docs_dir

    if not docs_dir.is_dir():
        print(f"Error: Documentation directory not found: {docs_dir}", file=sys.stderr)
        sys.exit(1)

    total_errors, report = audit_documentation(ragic_path, docs_dir, strict=args.strict)

    if args.json:
        print(json.dumps({"total_errors": total_errors, "report": report}, indent=2, ensure_ascii=False))
    else:
        print_report(total_errors, report)

    if total_errors > 0 and args.strict:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
