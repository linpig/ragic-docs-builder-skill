#!/usr/bin/env python3
"""
extract_ragic_schema.py
Extracts comprehensive schema, fields, subtables, and action buttons from a .ragic archive
or a directory of Ragic NUI definitions.

Designed to be robust across any Ragic project and arbitrary directory nesting.
"""

from __future__ import annotations

import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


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
    """Parses raw NUI option strings into structured attributes."""
    parsed: dict[str, Any] = {
        "is_required": False,
        "is_readonly": False,
        "is_autogen": False,
        "autogen_pattern": None,
        "selection_choices": [],
        "field_type_hint": "text",
        "formula": None,
        "raw": opts_str,
    }
    if not opts_str:
        return parsed

    items = re.split(r"[&,]", opts_str)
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
            elif k == "sel":
                parsed["selection_choices"] = [c for c in v.split(";") if c]
                parsed["field_type_hint"] = "selection"
            elif k == "fmt_d":
                parsed["field_type_hint"] = "date"
            elif k == "fmt_n":
                parsed["field_type_hint"] = "numeric"
            elif k == "cal":
                parsed["formula"] = v
                parsed["field_type_hint"] = "formula"
            elif k == "email":
                parsed["field_type_hint"] = "email"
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

            # Parse fields
            fields = []
            for l in lines:
                if l.startswith("D,") or l.startswith("L,"):
                    f_parts = l.split(",", 5)
                    if len(f_parts) >= 5:
                        f_type = f_parts[0]
                        col = f_parts[1]
                        row = f_parts[2]
                        f_id = f_parts[3]
                        f_name = f_parts[4]
                        opts_str = f_parts[5] if len(f_parts) > 5 else ""
                        opts_parsed = parse_field_options(opts_str)

                        fields.append(
                            {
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
                                "selection_choices": opts_parsed["selection_choices"],
                                "formula": opts_parsed["formula"],
                                "raw_options": opts_str,
                            }
                        )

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
                                "userGroups": bdata.get("userGroups"),
                            }
                        )
                    except Exception:
                        pass

            # Parse subtables
            subtables = []
            for l in lines:
                if l.startswith("ST,"):
                    st_parts = l.split(",")
                    if len(st_parts) >= 4:
                        subtables.append(
                            {
                                "col": st_parts[1],
                                "row": st_parts[2],
                                "id": st_parts[3],
                                "raw": l,
                            }
                        )

            mod_meta = schema["modules"].get(mod_id, {})
            sheet_info = {
                "module_id": mod_id,
                "module_name": mod_meta.get("name", mod_id),
                "sheet_code": sheet_code,
                "title": title,
                "description": desc,
                "buttons": buttons,
                "subtables_count": len(subtables),
                "subtables": subtables,
                "fields_count": len(fields),
                "fields": fields,
            }
            schema["sheets"].append(sheet_info)

    return schema


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 extract_ragic_schema.py <path-to-package.ragic>")
        sys.exit(1)

    res = extract_from_ragic(sys.argv[1])
    try:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
