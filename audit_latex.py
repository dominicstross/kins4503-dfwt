import json
import re
from pathlib import Path

# Folder containing your chapter subfolders / JSON modules
CONTENT_DIR = Path("content")

# Patterns to check inside parsed JSON string values
LATEX_PATTERNS = [
    (r"\$\$[\s\S]+?\$\$", "Display math ($$...$$)"),
    (r"(?<!\\)\$[^0-9\s][^$\n]{0,80}?\$", "Inline math ($...$)"),
    (r"\\\(|\\\)|\\\[|\\\]", "Bracket/paren math delimiters"),
    (
        r"\\(?:frac|sqrt|times|div|cdot|alpha|beta|gamma|delta|Delta|theta|lambda|mu|sigma|Sigma|omega|Omega|sum|int|left|right|text|mathrm|mathbf|vec|hat|bar|approx|neq|leq|geq|pm|infty|degree)\b",
        "LaTeX command",
    ),
    (r"[_^]\{[^}]+\}", "LaTeX subscript/superscript braces (_{} or ^{})"),
]

compiled_patterns = [(re.compile(pat), label) for pat, label in LATEX_PATTERNS]


def scan_strings(node, path="root"):
    """Recursively yield (json_path, string_value) from parsed JSON."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            yield from scan_strings(item, f"{path}[{idx}]")
    elif isinstance(node, dict):
        for key, val in node.items():
            yield from scan_strings(val, f"{path}.{key}")


def main():
    json_files = sorted(CONTENT_DIR.rglob("*.json"))
    flagged_files = 0
    invalid_files = 0

    for file_path in json_files:
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            invalid_files += 1
            print(f"[INVALID JSON] {file_path} -> Line {e.lineno}, Col {e.colno}: {e.msg}")
            continue

        file_hits = []
        for json_path, text in scan_strings(data):
            for regex, label in compiled_patterns:
                for match in regex.finditer(text):
                    snippet = match.group(0).replace("\n", " ")
                    file_hits.append((json_path, label, snippet))

        if file_hits:
            flagged_files += 1
            print(f"\n=== {file_path} ({len(file_hits)} match(es)) ===")
            for json_path, label, snippet in file_hits:
                print(f"  - [{label}] at {json_path}: {snippet!r}")

    print(
        f"\nDone. Scanned {len(json_files)} files | "
        f"Flagged: {flagged_files} | Invalid JSON: {invalid_files}"
    )


if __name__ == "__main__":
    main()