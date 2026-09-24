import os
import re

DOCS_DIR = "/Users/pig/Web/Ragic/projects/DAQUAN/manual-site/src/content/docs"

def buttonize_action(match):
    prefix = match.group(1) or "" # e.g. ** or empty
    name = match.group(2).strip()
    suffix = match.group(3) or "" # e.g. ** or empty

    # Skip if inside link or code
    if name in ['成立專案']:
        return f'<span class="ragic-btn ragic-btn-gold">⚡ {name}</span>'
    elif name in ['儲存', 'Save']:
        return f'<span class="ragic-btn ragic-btn-save">💾 {name}</span>'
    elif name in ['作廢發票']:
        return f'<span class="ragic-btn ragic-btn-danger">⚡ {name}</span>'
    else:
        return f'<span class="ragic-btn">⚡ {name}</span>'

def process_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    new_lines = []
    in_frontmatter = False
    frontmatter_count = 0
    in_codeblock = False

    for line in lines:
        if line.strip() == "---":
            frontmatter_count += 1
            if frontmatter_count == 1:
                in_frontmatter = True
            elif frontmatter_count == 2:
                in_frontmatter = False
            new_lines.append(line)
            continue

        if in_frontmatter:
            new_lines.append(line)
            continue

        if line.strip().startswith("```"):
            in_codeblock = not in_codeblock
            new_lines.append(line)
            continue

        if in_codeblock:
            new_lines.append(line)
            continue

        # Skip heading lines if it starts with #
        # (Though we can still style inline if desired, but let's check)
        # Also skip admonition titles like :::danger[...]
        if line.startswith(":::") and "[" in line:
            new_lines.append(line)
            continue

        # Replace **「儲存」（Save）** or 「儲存」（Save）
        line = re.sub(r'(\*\*)?「儲存」（Save）(\*\*)?', r'<span class="ragic-btn ragic-btn-save">💾 儲存 (Save)</span>', line)
        line = re.sub(r'(\*\*)?「儲存」\(Save\)(\*\*)?', r'<span class="ragic-btn ragic-btn-save">💾 儲存 (Save)</span>', line)

        # Replace (**)?【([^】]+)】(**)?
        # Avoid already replaced tags like <span ...>
        def repl(m):
            name = m.group(2).strip()
            # If name already has html or is not an action button
            return buttonize_action(m)

        line = re.sub(r'(\*\*)?【([^】]+)】(\*\*)?', repl, line)

        new_lines.append(line)

    new_content = "\n".join(new_lines)
    if new_content != content:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(new_content)
        print(f"Updated: {filepath}")

def main():
    for root, dirs, files in os.walk(DOCS_DIR):
        for file in files:
            if file.endswith(".mdx") or file.endswith(".md"):
                process_file(os.path.join(root, file))

if __name__ == "__main__":
    main()
