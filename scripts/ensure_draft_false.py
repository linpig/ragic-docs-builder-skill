#!/usr/bin/env python3
import os
from pathlib import Path

docs_dir = Path("manual-site/src/content/docs")

for p in docs_dir.rglob("*.mdx"):
    content = p.read_text(encoding="utf-8")
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            fm = parts[1]
            if "draft:" not in fm:
                new_fm = fm.strip() + "\ndraft: false\n"
                new_content = f"---{new_fm}---{parts[2]}"
                p.write_text(new_content, encoding="utf-8")
                print(f"Updated {p.name}")
            else:
                print(f"Already had draft in {p.name}")
