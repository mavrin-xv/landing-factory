#!/usr/bin/env python3
"""Turn the tokens of one to three recon files into a draft theme file for the page skeleton.

Usage:
  python3 recon_theme.py <a-recon.json> [<b-recon.json> ...] --out theme.json
  python3 recon_theme.py ref-recon.json --out theme.json --accent "#2f6b4f" --display "Fraunces, serif"

Reads the "tokens" object recon.py writes (fonts, colors, backgrounds, radii, body_background) and
picks, by element count across all the files given:
  paper    the most common body background
  ink      the most common text color that contrasts with paper
  muted    the next text color between ink and paper
  accent   the most common saturated color among backgrounds and text colors
  card     paper, lightened a little
  line     paper, darkened a little
  radius   the most common radius under 100px
  display  the family of the largest font size; text: the family with the most elements
  base     the most common font size between 14px and 20px
  step     4px (the skeleton's spacing step; change by hand if your grid differs)
A flag (--ink, --paper, --card, --muted, --line, --accent, --radius, --display, --text, --base,
--step) beats what was measured. Pure black is nudged to an off-black, since design_lint fails it.
The result is a draft: open the reference screenshots next to it and correct what the count got
wrong. Then: apply_theme.py theme.json css/site.css, and design_lint.py page.html --theme theme.json.
Standard library only.
"""
import argparse, colorsys, json, re, sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOKENS = ["ink", "paper", "card", "muted", "line", "accent", "radius", "display", "text", "base", "step"]
DEFAULT = {"ink": "#1f1a17", "paper": "#f7f3ee", "card": "#fffdf9", "muted": "#6b625b", "line": "#e4ddd4",
           "accent": "#b4532a", "radius": "14px", "display": "Georgia, \"Times New Roman\", serif",
           "text": "system-ui, -apple-system, \"Segoe UI\", sans-serif", "base": "1rem", "step": "4px"}
SERIF = ("georgia", "times", "garamond", "playfair", "merriweather", "fraunces", "lora", "serif")


def rgb(s):
    s = str(s).strip()
    m = re.match(r"rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,/\s]+([\d.]+))?", s)
    if m:
        if m.group(4) is not None and float(m.group(4)) < 0.5:
            return None
        return tuple(int(m.group(i)) for i in (1, 2, 3))
    m = re.match(r"#([0-9a-fA-F]{6})$", s)
    return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m else None


def hexs(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in c)


def lum(c):
    return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255


def sat(c):
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in c))
    return s if 0.15 < l < 0.85 else 0


def shift(c, d):
    return tuple(x + d for x in c)


def family(name):
    name = name.strip().strip("'\"")
    generic = "serif" if any(k in name.lower() for k in SERIF) else "sans-serif"
    quoted = f'"{name}"' if " " in name else name
    return f"{quoted}, {generic}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recon", nargs="+", help="one to three <name>-recon.json files")
    ap.add_argument("--out", help="theme file to write (default: print)")
    for t in TOKENS:
        ap.add_argument("--" + t)
    a = ap.parse_args()
    text, bg, body, radii, fam, sizes, biggest = Counter(), Counter(), Counter(), Counter(), Counter(), Counter(), (0, None)
    for path in a.recon:
        try:
            with open(path, encoding="utf-8") as f:
                tok = json.load(f).get("tokens") or {}
        except (OSError, ValueError, AttributeError) as e:
            sys.exit(f"recon: cannot read {path}: {e}")
        for v, n in tok.get("colors") or []:
            if rgb(v): text[rgb(v)] += n
        for v, n in tok.get("backgrounds") or []:
            if rgb(v): bg[rgb(v)] += n
        if rgb(tok.get("body_background") or ""):
            body[rgb(tok["body_background"])] += 1
        for v, n in tok.get("radii") or []:
            m = re.match(r"([\d.]+)px", str(v))
            if m and 0 < float(m.group(1)) < 100:
                radii[f"{float(m.group(1)):g}px"] += n
        for v, n in tok.get("fonts") or []:
            parts = [x.strip() for x in str(v).split("|")]
            m = re.match(r"([\d.]+)px", parts[1]) if len(parts) > 1 else None
            if not parts[0] or not m:
                continue
            fam[parts[0]] += n
            px = float(m.group(1))
            if 14 <= px <= 20:
                sizes[f"{px:g}px"] += n
            if px > biggest[0]:
                biggest = (px, parts[0])
    theme, notes = dict(DEFAULT), []
    if body:
        paper = body.most_common(1)[0][0]; theme["paper"] = hexs(paper)
    else:
        paper = rgb(DEFAULT["paper"]); notes.append("paper: no body background measured, kept the default")
    dark = lum(paper) < 0.5
    inks = [c for c, _ in text.most_common() if abs(lum(c) - lum(paper)) > 0.45 and sat(c) < 0.5]
    if inks:
        ink = inks[0]
        if max(ink) < 12:
            ink = (26, 24, 22); notes.append("ink: pure black nudged to #1a1816")
        theme["ink"] = hexs(ink)
        mut = [c for c, _ in text.most_common() if c != inks[0] and 0.15 < abs(lum(c) - lum(paper)) and sat(c) < 0.5
               and abs(lum(c) - lum(paper)) < abs(lum(inks[0]) - lum(paper))]
        if mut:
            theme["muted"] = hexs(mut[0])
        else:
            theme["muted"] = hexs(tuple((i * 6 + p * 4) / 10 for i, p in zip(ink, paper))); notes.append("muted: mixed from ink and paper")
    else:
        notes.append("ink: no contrasting text color measured, kept the default")
    acc = Counter()
    for c, n in bg.items():
        if sat(c) > 0.35: acc[c] += n * 2
    for c, n in text.items():
        if sat(c) > 0.35: acc[c] += n
    if acc:
        theme["accent"] = hexs(acc.most_common(1)[0][0])
        if len(acc) > 1:
            notes.append("accent: " + str(len(acc)) + " saturated colors found, took the most used; others: "
                         + ", ".join(hexs(c) for c, _ in acc.most_common()[1:4]))
    else:
        notes.append("accent: no saturated color measured, kept the default")
    theme["card"] = hexs(shift(paper, 14 if dark else 8))
    theme["line"] = hexs(shift(paper, 34 if dark else -20))
    if radii: theme["radius"] = radii.most_common(1)[0][0]
    if fam: theme["text"] = family(fam.most_common(1)[0][0])
    if biggest[1]: theme["display"] = family(biggest[1])
    if sizes: theme["base"] = sizes.most_common(1)[0][0]
    for t in TOKENS:
        if getattr(a, t):
            theme[t] = getattr(a, t)
    out = {"_comment": "Draft theme from " + ", ".join(p.replace("\\", "/").split("/")[-1] for p in a.recon)
                       + ". Check it against the screenshots, then run apply_theme.py."}
    out.update((t, theme[t]) for t in TOKENS)
    s = json.dumps(out, indent=2, ensure_ascii=False) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
        print(f"recon_theme: wrote {a.out} from {len(a.recon)} recon file(s)")
    else:
        sys.stdout.write(s)
    for n in notes:
        print("NOTE", n, file=sys.stderr if not a.out else sys.stdout)


if __name__ == "__main__":
    main()
