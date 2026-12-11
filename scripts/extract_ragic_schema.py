#!/usr/bin/env python3
"""
extract_ragic_schema.py
Extracts comprehensive schema, fields, subtables, selection choices, formulas,
Link & Load relations, and action buttons from a .ragic archive or NUI files.

Features:
- Robust NUI option parsing (does not break formulas containing commas or brackets).
- Accurate f= formula extraction (detects calculations, business thresholds).
- S, line parsing for exact dropdown choices and link targets.
- Clear separation between Header Fields (單據基本資料) and Subtables (商品明細列表).
- Section header extraction (F, lines) for human-readable subtable/section names.
- Link & Load relationship tracking (which field triggers the load, which remote field is fetched).
- Action button workflow extraction (including copyAsUnsavedData target sheet).
- CLI modes: JSON (default), --summary (compact overview), --markdown (ready for prompts).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Optional


def parse_nui_path(path_str: str) -> tuple[str, str]:
    """Dynamically parses module_id and sheet_code regardless of zip depth or folder nesting."""
    parts = path_str.replace("\\", "/").strip("/").split("/")
    filename = parts[-1]
    sheet_code = filename.replace("_index.nui", "").replace("_index_t.nui", "")

    # Standard Ragic format: cust/def/app/<account>/<module>/<sheet>_index.nui
    if "app" in parts:
        try:
            app_idx = parts.index("app")
            # parts[app_idx + 1] is account name
            remaining = parts[app_idx + 2 : -1]
            if len(remaining) >= 1:
                return remaining[0], sheet_code
            return "default", sheet_code
        except (ValueError, IndexError):
            pass

    # Generic subfolder format: <module>/<sheet>_index.nui
    if len(parts) >= 2:
        return parts[-2], sheet_code

    return "default", sheet_code


def parse_config_path(path_str: str) -> str:
    """Extracts module id from a config.xml path dynamically."""
    parts = path_str.replace("\\", "/").strip("/").split("/")
    if "app" in parts:
        try:
            app_idx = parts.index("app")
            remaining = parts[app_idx + 2 : -1]
            if len(remaining) >= 1:
                return remaining[0]
            return "default"
        except (ValueError, IndexError):
            pass
    if len(parts) >= 2:
        return parts[-2]
    return "default"


def parse_field_options(opts_str: str) -> dict[str, Any]:
    """
    Parses raw NUI option strings into structured attributes safely without
    splitting formulas or expressions containing commas.
    """
    parsed: dict[str, Any] = {
        "is_required": False,
        "is_readonly": False,
        "is_autogen": False,
        "autogen_pattern": None,
        "default_value": None,
        "selection_choices": [],
        "field_type_hint": "text",
        "formula": None,
        "is_link": False,
        "is_loaded": False,
        "loaded_from_field_id": None,
        "loaded_remote_field_id": None,
        "raw": opts_str,
    }
    if not opts_str:
        return parsed

    # In Ragic NUI, options on field lines are strictly separated by '&'
    items = opts_str.split("&")
    for item in items:
        if "=" in item:
            k, v = item.split("=", 1)
            k = k.strip()
            v = v.strip()
            if k == "must" and v in ("1", "true"):
                parsed["is_required"] = True
            elif k == "ro" and v in ("1", "true"):
                parsed["is_readonly"] = True
            elif k == "ag":
                parsed["is_autogen"] = True
                parsed["autogen_pattern"] = v
            elif k == "dv":
                parsed["default_value"] = v
            elif k == "sel":
                parsed["selection_choices"] = [c.strip() for c in v.split(";") if c.strip()]
                parsed["field_type_hint"] = "selection"
            elif k == "fmt_d":
                parsed["field_type_hint"] = "date"
                parsed["date_format"] = v
            elif k == "fmt_n":
                parsed["field_type_hint"] = "numeric"
                parsed["numeric_format"] = v
            elif k == "f":
                parsed["formula"] = v
                parsed["field_type_hint"] = "formula"
            elif k == "cal":
                parsed["formula"] = v
                parsed["field_type_hint"] = "formula"
            elif k == "email":
                parsed["field_type_hint"] = "email"
            elif k == "lnls":
                parsed["is_link"] = True
            elif k == "lnlsselect":
                parsed["is_loaded"] = True
            elif k == "l":
                parsed["loaded_from_field_id"] = v
            elif k == "vd":
                parsed["loaded_remote_field_id"] = v
            parsed[k] = v
        else:
            item_clean = item.strip()
            if item_clean:
                parsed[item_clean] = True

    return parsed


def extract_from_ragic(ragic_path: str) -> dict[str, Any]:
    if not os.path.exists(ragic_path):
        print(f"Error: File not found: {ragic_path}", file=sys.stderr)
        sys.exit(1)

    with zipfile.ZipFile(ragic_path, "r") as z:
        namelist = z.namelist()
        nui_files = sorted(
            [
                n
                for n in namelist
                if n.endswith("_index.nui")
                and ".del" not in n
                and "ragic-setup" not in n
            ]
        )

        schema: dict[str, Any] = {"modules": {}, "sheets": []}

        # 1. Parse module config.xml files if present
        config_files = sorted(
            [
                n
                for n in namelist
                if n.endswith("config.xml")
                and ".del" not in n
                and "ragic-setup" not in n
            ]
        )
        for cf in config_files:
            try:
                root = ET.fromstring(z.read(cf).decode("utf-8", errors="ignore"))
                mod_id = parse_config_path(cf)
                name = root.findtext("name") or mod_id
                desc = root.findtext("desc") or ""
                schema["modules"][mod_id] = {"name": name, "desc": desc}
            except Exception:
                pass

        # 2. Parse sheets
        for nf in nui_files:
            content = z.read(nf).decode("utf-8", errors="ignore")
            lines = content.splitlines()

            mod_id, sheet_code = parse_nui_path(nf)

            title = sheet_code
            desc = ""
            if len(lines) > 0 and lines[0].startswith("N,"):
                n_parts = lines[0].split(",")
                if len(n_parts) >= 2 and n_parts[1].strip():
                    title = n_parts[1].strip()
                if len(n_parts) >= 3:
                    desc = n_parts[2].strip()

            # Parse selections from S, lines
            # Format: S,<field_id>,<link_target_or_empty>,<choices...>
            field_selections: dict[str, list[str]] = {}
            field_link_targets: dict[str, str] = {}
            for l in lines:
                if l.startswith("S,"):
                    s_parts = l.split(",")
                    if len(s_parts) >= 2:
                        s_fid = s_parts[1].strip()
                        target = s_parts[2].strip() if len(s_parts) >= 3 else ""
                        choices = [c.strip() for c in s_parts[3:] if c.strip()]
                        if target:
                            field_link_targets[s_fid] = target
                        if choices:
                            field_selections[s_fid] = choices

            # Parse section headers from F, lines
            # Format: F,<col>,<row>,,<section_title>,cs=...
            section_headers: dict[str, str] = {}
            for l in lines:
                if l.startswith("F,"):
                    f_parts = l.split(",")
                    if len(f_parts) >= 5:
                        f_row = f_parts[2].strip()
                        f_title = f_parts[4].strip()
                        if f_title:
                            section_headers[f_row] = f_title

            # Parse subtables declarations
            # Format: ST,<col>,<row>,<subtable_id>,...
            subtables_def: dict[str, dict[str, Any]] = {}
            for l in lines:
                if l.startswith("ST,"):
                    st_parts = l.split(",")
                    if len(st_parts) >= 4:
                        st_col = st_parts[1].strip()
                        st_row = st_parts[2].strip()
                        st_id = st_parts[3].strip()
                        # Infer human-readable name from closest section header
                        st_name = "明細清單"
                        # Look for section header on row - 1 or row
                        prev_row = str(int(st_row) - 1) if st_row.isdigit() else ""
                        if prev_row in section_headers:
                            st_name = section_headers[prev_row]
                        elif st_row in section_headers:
                            st_name = section_headers[st_row]

                        subtables_def[st_row] = {
                            "id": st_id,
                            "row": st_row,
                            "col": st_col,
                            "name": st_name,
                            "fields": [],
                        }

            # Parse action buttons
            buttons = []
            for l in lines:
                if l.startswith("K,{"):
                    try:
                        bdata = json.loads(l[2:])
                        buttons.append(
                            {
                                "name": bdata.get("name"),
                                "action": bdata.get("action"),
                                "type": bdata.get("type"),
                                "category": bdata.get("category"),
                                "userGroups": bdata.get("userGroups"),
                            }
                        )
                    except Exception:
                        pass

            # Parse copyAsUnsavedData workflows if embedded in script
            copy_actions = []
            script_full = "\n".join(lines)
            copy_matches = re.finditer(
                r"db\.copyAsUnsavedData\(JSON\.stringify\(\s*({.*?})\s*\)",
                script_full,
                re.DOTALL,
            )
            for m in copy_matches:
                try:
                    cdata = json.loads(m.group(1))
                    copy_actions.append(
                        {
                            "source_path": cdata.get("THIS_PATH"),
                            "target_path": cdata.get("NEW_PATH"),
                            "copy_mapping": cdata.get("COPY", {}),
                        }
                    )
                except Exception:
                    pass

            # Parse fields
            fields_by_id: dict[str, dict[str, Any]] = {}
            all_fields = []
            for l in lines:
                if l.startswith("D,") or l.startswith("L,"):
                    f_parts = l.split(",", 5)
                    if len(f_parts) >= 5:
                        f_type = f_parts[0]
                        col = f_parts[1].strip()
                        row = f_parts[2].strip()
                        f_id = f_parts[3].strip()
                        f_name = f_parts[4].strip()
                        opts_str = f_parts[5] if len(f_parts) > 5 else ""
                        opts_parsed = parse_field_options(opts_str)

                        # Merge selections from S, lines if available
                        choices = opts_parsed["selection_choices"]
                        if f_id in field_selections:
                            choices = field_selections[f_id]
                            opts_parsed["field_type_hint"] = "selection"

                        # Merge link targets
                        link_target = field_link_targets.get(f_id)

                        is_subtable_field = row in subtables_def
                        subtable_id = subtables_def[row]["id"] if is_subtable_field else None

                        field_obj = {
                            "id": f_id,
                            "name": f_name,
                            "col": col,
                            "row": row,
                            "type": "Link" if f_type == "L" else "Data",
                            "field_type_hint": opts_parsed["field_type_hint"],
                            "is_required": opts_parsed["is_required"],
                            "is_readonly": opts_parsed["is_readonly"],
                            "is_autogen": opts_parsed["is_autogen"],
                            "autogen_pattern": opts_parsed["autogen_pattern"],
                            "default_value": opts_parsed["default_value"],
                            "selection_choices": choices,
                            "formula": opts_parsed["formula"],
                            "is_link": opts_parsed["is_link"] or bool(link_target),
                            "link_target": link_target,
                            "is_loaded": opts_parsed["is_loaded"],
                            "loaded_from_field_id": opts_parsed["loaded_from_field_id"],
                            "loaded_from_field_name": None,  # Will resolve in second pass
                            "is_subtable": is_subtable_field,
                            "subtable_id": subtable_id,
                            "raw_options": opts_str,
                        }
                        fields_by_id[f_id] = field_obj
                        all_fields.append(field_obj)

            # Second pass: resolve loaded_from_field_name
            for f in all_fields:
                if f["loaded_from_field_id"] and f["loaded_from_field_id"] in fields_by_id:
                    f["loaded_from_field_name"] = fields_by_id[f["loaded_from_field_id"]]["name"]

            # Separate header fields and subtable fields
            header_fields = []
            for f in all_fields:
                if f["is_subtable"]:
                    st_row = f["row"]
                    if st_row in subtables_def:
                        subtables_def[st_row]["fields"].append(f)
                else:
                    header_fields.append(f)

            mod_meta = schema["modules"].get(mod_id, {})
            subtables_list = list(subtables_def.values())

            sheet_info = {
                "module_id": mod_id,
                "module_name": mod_meta.get("name", mod_id),
                "sheet_code": sheet_code,
                "path": f"/{mod_id}/{sheet_code}",
                "title": title,
                "description": desc,
                "buttons": buttons,
                "copy_workflows": copy_actions,
                "subtables_count": len(subtables_list),
                "subtables": subtables_list,
                "header_fields_count": len(header_fields),
                "header_fields": header_fields,
                "all_fields_count": len(all_fields),
                "all_fields": all_fields,
            }
            schema["sheets"].append(sheet_info)

    return schema


def generate_markdown_summary(schema: dict[str, Any]) -> str:
    """Generates an unambiguous, compact Markdown specification designed for LLM prompts."""
    lines = []
    lines.append("# Ragic 系統精確 Schema 規範手冊 (Zero-Hallucination Reference)\n")
    lines.append("> ⚠️ **零腦補原則 (Zero-Hallucination Policy)**：")
    lines.append("> 撰寫手冊時，所有出現的表單欄位名稱必須 100% 精確符合以下清單。")
    lines.append("> 嚴禁發明、推測或補齊不存在之欄位（如規格容量、計量單位等）。")
    lines.append("> 所有常數門檻與業務規則，必須嚴格依照 `formula`（公式）與選項撰寫。\n")

    for s in schema.get("sheets", []):
        lines.append(f"## 表單：{s['title']} (`{s['path']}`)")
        if s.get("description"):
            lines.append(f"**說明**：{s['description']}")

        # Action Buttons
        if s.get("buttons"):
            btn_strs = [f"`{b['name']}`" for b in s["buttons"] if b.get("name")]
            lines.append(f"- **動作按鈕**：{', '.join(btn_strs)}")

        # Copy Workflows
        if s.get("copy_workflows"):
            for cw in s["copy_workflows"]:
                lines.append(f"- **轉單流程**：一鍵轉至 `{cw.get('target_path')}`")

        # Header fields
        lines.append("\n### 1. 單據基本資料（主表表頭欄位）")
        lines.append("| 欄位名稱 | 必填 | 性質 / 類型 | 預設值 / 選項 / 公式 | 關聯連動 (Link & Load) |")
        lines.append("| :--- | :---: | :--- | :--- | :--- |")
        for f in s.get("header_fields", []):
            req_str = "✅ 必填" if f["is_required"] else ("唯讀" if f["is_readonly"] else "選填")
            type_str = f["field_type_hint"]
            extra = []
            if f.get("autogen_pattern"):
                extra.append(f"自動編號 `{f['autogen_pattern']}`")
            if f.get("default_value"):
                extra.append(f"預設 `{f['default_value']}`")
            if f.get("selection_choices"):
                choices_str = ", ".join(f["selection_choices"][:6])
                if len(f["selection_choices"]) > 6:
                    choices_str += f" 等 {len(f['selection_choices'])} 項"
                extra.append(f"選項: [{choices_str}]")
            if f.get("formula"):
                extra.append(f"公式: `{f['formula']}`")
            extra_str = "; ".join(extra) if extra else "-"

            link_str = "-"
            if f.get("is_loaded") and f.get("loaded_from_field_name"):
                link_str = f"從 `{f['loaded_from_field_name']}` 連動帶入"
            elif f.get("is_link"):
                link_str = f"選單選取 ({f.get('link_target') or '關聯表'})"

            lines.append(f"| **{f['name']}** | {req_str} | {type_str} | {extra_str} | {link_str} |")

        # Subtables
        if s.get("subtables"):
            for st in s["subtables"]:
                lines.append(f"\n### 2. 商品明細清單：{st['name']} (Subtable ID: {st['id']})")
                lines.append("| 欄位名稱 | 必填 | 性質 / 類型 | 預設值 / 選項 / 公式 | 關聯連動 (Link & Load) |")
                lines.append("| :--- | :---: | :--- | :--- | :--- |")
                for f in st.get("fields", []):
                    req_str = "✅ 必填" if f["is_required"] else ("唯讀" if f["is_readonly"] else "選填")
                    type_str = f["field_type_hint"]
                    extra = []
                    if f.get("default_value"):
                        extra.append(f"預設 `{f['default_value']}`")
                    if f.get("selection_choices"):
                        choices_str = ", ".join(f["selection_choices"][:6])
                        extra.append(f"選項: [{choices_str}]")
                    if f.get("formula"):
                        extra.append(f"公式: `{f['formula']}`")
                    extra_str = "; ".join(extra) if extra else "-"

                    link_str = "-"
                    if f.get("is_loaded") and f.get("loaded_from_field_name"):
                        link_str = f"從 `{f['loaded_from_field_name']}` 連動帶入"
                    elif f.get("is_link"):
                        link_str = f"選單選取 ({f.get('link_target') or '關聯表'})"

                    lines.append(f"| **{f['name']}** | {req_str} | {type_str} | {extra_str} | {link_str} |")

        lines.append("\n---\n")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Extract comprehensive Ragic schema, fields, subtables, formulas, and action buttons."
    )
    parser.add_argument("ragic_package", help="Path to .ragic package file")
    parser.add_argument(
        "--format",
        choices=["json", "summary", "markdown"],
        default="json",
        help="Output format: 'json' (default), 'summary', or 'markdown'",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output file path (default: stdout)",
    )

    args = parser.parse_args()

    schema = extract_from_ragic(args.ragic_package)

    if args.format == "markdown":
        output_text = generate_markdown_summary(schema)
    elif args.format == "summary":
        summary_obj = {
            "total_sheets": len(schema["sheets"]),
            "sheets": [
                {
                    "path": s["path"],
                    "title": s["title"],
                    "header_fields": [f["name"] for f in s["header_fields"]],
                    "subtables": [
                        {"name": st["name"], "fields": [f["name"] for f in st["fields"]]}
                        for st in s["subtables"]
                    ],
                    "buttons": [b["name"] for b in s["buttons"]],
                }
                for s in schema["sheets"]
            ],
        }
        output_text = json.dumps(summary_obj, ensure_ascii=False, indent=2)
    else:
        output_text = json.dumps(schema, ensure_ascii=False, indent=2)

    if args.output:
        Path(args.output).write_text(output_text, encoding="utf-8")
        print(f"✅ Schema exported to: {args.output}")
    else:
        try:
            print(output_text)
        except BrokenPipeError:
            try:
                sys.stdout.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
