#!/usr/bin/env python3
"""Write a theme file into the :root block of a stylesheet, or check that the two agree.

Usage:
  python3 apply_theme.py <theme.json> <site.css>           rewrite the token values in :root
  python3 apply_theme.py <theme.json> <site.css> --check   exit 1 if the CSS differs from the theme
  python3 apply_theme.py <theme.json> <site.css> --out new.css

theme.json is a flat object, token name to CSS value (template: templates/theme.example.json):
  {"ink": "#1f1a17", "paper": "#f7f3ee", "card": "#fffdf9", "muted": "#6b625b", "line": "#e4ddd4",
   "accent": "#b4532a", "radius": "14px", "display": "Georgia, serif", "text": "system-ui, sans-serif",
   "base": "1rem", "step": "4px"}
Keys that start with "_" are comments. A token the :root block already has gets its value replaced
and keeps its trailing comment; a token it does not have is added at the end of the block. Nothing
outside the first :root block is touched. Run design_lint.py --theme after it.
Standard library only.
"""
import argparse, json, re, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_theme(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"theme: cannot read {path}: {e}")
    if not isinstance(data, dict):
        sys.exit(f"theme: {path} must be a JSON object of token: value")
    out = {}
    for k, v in data.items():
        if k.startswith("_") or not isinstance(v, (str, int, float)) or isinstance(v, bool):
            continue
        v = str(v).strip()
        if not v or re.search(r"[;{}<>]", v):
            sys.exit(f"theme: bad value for {k!r}: {v!r} (no ; {{ }} < > in a token value)")
        out[k.lstrip("-")] = v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("theme"); ap.add_argument("css")
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if the CSS differs from the theme")
    ap.add_argument("--out", help="write here instead of over the stylesheet")
    a = ap.parse_args()
    theme = load_theme(a.theme)
    with open(a.css, encoding="utf-8", newline="") as f:
        css = f.read()
    m = re.search(r":root\s*\{(.*?)\}", css, re.S)
    if not m:
        sys.exit(f"{a.css}: no :root block")
    body, changed, added = m.group(1), [], []
    for k, v in theme.items():
        rx = re.compile(r"(--" + re.escape(k) + r"\s*:\s*)([^;]+)(;)")
        hit = rx.search(body)
        if not hit:
            added.append(k)
            nl = "\r\n" if "\r\n" in body else "\n"
            body = body.rstrip() + f"{nl}  --{k}: {v};{nl}"
        elif re.sub(r"\s+", " ", hit.group(2).strip()).lower() != re.sub(r"\s+", " ", v).lower():
            changed.append(f"--{k}: {hit.group(2).strip()} -> {v}")
            body = body[:hit.start(2)] + v + body[hit.end(2):]
    for c in changed:
        print("changed" if not a.check else "differs", c)
    for k in added:
        print("added" if not a.check else "missing", f"--{k}: {theme[k]}")
    n = len(changed) + len(added)
    if a.check:
        print("apply_theme: CSS matches the theme" if not n else f"apply_theme: {n} token(s) differ")
        sys.exit(1 if n else 0)
    dest = a.out or a.css
    if n or a.out:
        with open(dest, "w", encoding="utf-8", newline="") as f:
            f.write(css[:m.start(1)] + body + css[m.end(1):])
    print(f"apply_theme: {n} token(s) written to {dest}" if n else "apply_theme: nothing to change")


if __name__ == "__main__":
    main()
