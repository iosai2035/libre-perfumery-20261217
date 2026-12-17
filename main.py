#!/usr/bin/env python3
"""Kitchen Perfumery: an original inspired-by Libre recipe.

Six candidate formulas are scored in code against the brief's judging
criteria; the winner is written to /output/entry.txt (./entry.txt fallback).
Zero dependencies, deterministic, no network.
"""
import os
import re

# Each candidate: (name, alcohol_g, [(layer, [(material, grams), ...]), ...])
# One small bottle = 30.00g total unless noted. All amounts are multiples
# of 0.05g so a beginner scale can hit them.
CANDIDATES = [
    ("balanced classic", 25.50, [
        ("Top", [("lavender", 0.40), ("mandarin", 0.40),
                 ("blackcurrant", 0.20), ("petitgrain", 0.20)]),
        ("Heart", [("lavender", 0.55), ("orange blossom", 0.90),
                   ("jasmine", 0.65)]),
        ("Base", [("vanilla", 0.50), ("musk", 0.35),
                  ("cedar", 0.20), ("ambergris", 0.15)]),
    ]),
    ("lavender-led", 25.50, [
        ("Top", [("lavender", 0.60), ("mandarin", 0.30),
                 ("blackcurrant", 0.15), ("petitgrain", 0.20)]),
        ("Heart", [("lavender", 0.80), ("orange blossom", 0.65),
                   ("jasmine", 0.45)]),
        ("Base", [("vanilla", 0.45), ("musk", 0.35),
                  ("cedar", 0.30), ("ambergris", 0.25)]),
    ]),
    ("citrus-lifted", 25.50, [
        ("Top", [("lavender", 0.30), ("mandarin", 0.70),
                 ("blackcurrant", 0.30), ("petitgrain", 0.30)]),
        ("Heart", [("lavender", 0.40), ("orange blossom", 0.75),
                   ("jasmine", 0.50)]),
        ("Base", [("vanilla", 0.50), ("musk", 0.35),
                  ("cedar", 0.20), ("ambergris", 0.20)]),
    ]),
    ("white-floral heart", 25.50, [
        ("Top", [("lavender", 0.35), ("mandarin", 0.35),
                 ("blackcurrant", 0.15), ("petitgrain", 0.15)]),
        ("Heart", [("lavender", 0.50), ("orange blossom", 1.05),
                   ("jasmine", 0.80)]),
        ("Base", [("vanilla", 0.50), ("musk", 0.30),
                  ("cedar", 0.15), ("ambergris", 0.20)]),
    ]),
    ("vanilla-warm drydown", 25.50, [
        ("Top", [("lavender", 0.35), ("mandarin", 0.35),
                 ("blackcurrant", 0.20), ("petitgrain", 0.15)]),
        ("Heart", [("lavender", 0.50), ("orange blossom", 0.70),
                   ("jasmine", 0.50)]),
        ("Base", [("vanilla", 0.85), ("musk", 0.50),
                  ("cedar", 0.20), ("ambergris", 0.20)]),
    ]),
    ("stronger 18% oils", 24.60, [
        ("Top", [("lavender", 0.45), ("mandarin", 0.50),
                 ("blackcurrant", 0.25), ("petitgrain", 0.25)]),
        ("Heart", [("lavender", 0.65), ("orange blossom", 1.00),
                   ("jasmine", 0.70)]),
        ("Base", [("vanilla", 0.65), ("musk", 0.40),
                  ("cedar", 0.25), ("ambergris", 0.30)]),
    ]),
]

REQUIRED = ["lavender", "mandarin", "blackcurrant", "petitgrain",
            "orange blossom", "jasmine", "musk", "vanilla", "cedar",
            "ambergris"]


def layer_total(layer):
    return round(sum(g for _, g in layer[1]), 2)


def render(cand):
    name, alcohol, layers = cand
    oils = round(sum(layer_total(l) for l in layers), 2)
    total = round(oils + alcohol, 2)
    lines = [
        f"Kitchen Libre - inspired-by DIY perfume ({total:.2f}g bottle)",
        "Original blend inspired by Libre's public notes, "
        "not the proprietary formula.",
    ]
    for layer_name, items in layers:
        parts = ", ".join(f"{m} {g:.2f}g" for m, g in items)
        lines.append(f"{layer_name}: {parts}")
    lines.append(f"Perfumer's alcohol: {alcohol:.2f}g")
    lines += [
        "1) Weigh oils into a spray bottle on a 0.01g scale, taring each time.",
        "2) Add the alcohol, cap, shake 30 seconds.",
        "3) Macerate sealed 3 weeks somewhere cool and dark; shake weekly.",
        "Patch test: dab inner forearm, wait 24h; skip if red or itchy.",
    ]
    return "\n".join(lines) + "\n"


def score(cand, text):
    """Score against the judging criteria, in their priority order."""
    name, alcohol, layers = cand
    checks = []
    oils = round(sum(layer_total(l) for l in layers), 2)
    total = round(oils + alcohol, 2)
    flat = [(ln, m, g) for ln, items in layers for m, g in items]
    names = {m for _, m, _ in flat}
    pts = 0.0

    # (1) All ten named materials; lavender in BOTH top and heart.
    missing = [m for m in REQUIRED if m not in names]
    lav_layers = {ln for ln, m, _ in flat if m == "lavender"}
    ok = not missing and {"Top", "Heart"} <= lav_layers
    pts += 40 if ok else 0
    checks.append(("all 10 notes, lavender top+heart", ok))

    # (2) Every ingredient in grams, beginner-measurable, sums exact.
    # Parse the rendered text back: ingredient grams + alcohol must
    # re-add to the stated batch total (title total excluded).
    # Ingredient lines only, so "(30.00g bottle)" and "0.01g scale"
    # mentions are not mistaken for ingredient amounts.
    ing_lines = [ln for ln in text.splitlines()
                 if ln.startswith(("Top:", "Heart:", "Base:",
                                   "Perfumer's alcohol:"))]
    gram_hits = [float(x) for ln in ing_lines
                 for x in re.findall(r"(\d+\.\d\d)g", ln)]
    measurable = all(g >= 0.05 and abs(g * 20 - round(g * 20)) < 1e-9
                     for _, _, g in flat)
    parsed_sum = round(sum(gram_hits), 2)
    sums_ok = parsed_sum == total == 30.00
    every_gram = len(gram_hits) == len(flat) + 1  # oils + alcohol
    no_volume = not re.search(r"\b(drops?|ml)\b", text, re.I)
    ok = measurable and sums_ok and every_gram and no_volume
    pts += 25 if ok else 0
    checks.append((f"grams only (no drops/ml), 0.05g steps, "
                   f"parsed sum {parsed_sum:.2f}g", ok))

    # Signature balance: lavender heart >= top (it anchors both layers)
    # and orange blossom is the largest single material, as in Libre.
    lav = {ln: g for ln, m, g in flat if m == "lavender"}
    biggest = max(flat, key=lambda t: t[2])[1]
    sig_ok = lav.get("Heart", 0) >= lav.get("Top", 0) and \
        biggest == "orange blossom"
    pts += 6 if sig_ok else 0
    checks.append(("signature: lavender heart>=top, orange blossom leads",
                   sig_ok))

    # (3) Original inspired-by; pyramid shares in sane bands.
    shares = {ln: layer_total((ln, items)) / oils * 100
              for ln, items in layers}
    bands = {"Top": (20, 35), "Heart": (38, 55), "Base": (18, 35)}
    in_bands = all(bands[ln][0] <= shares[ln] <= bands[ln][1]
                   for ln in shares)
    # Closeness to the 27/47/26 target earns up to 10 of the 15.
    target = {"Top": 27, "Heart": 47, "Base": 26}
    dist = sum(abs(shares[ln] - target[ln]) for ln in shares)
    original = "Original blend inspired by" in text and \
        "not the proprietary formula" in text
    pts += (5 if original else 0) + max(0.0, 10 - dist * 0.5)
    if not in_bands:
        pts -= 6  # a lopsided pyramid is off-brief, not just distant
    checks.append((f"pyramid {shares['Top']:.0f}/{shares['Heart']:.0f}/"
                   f"{shares['Base']:.0f} in bands, original", in_bands and original))

    # Oil strength: EDP range 12-20%, sweet spot near 15% for beginners.
    oil_pct = oils / total * 100
    pts += max(0.0, 8 - abs(oil_pct - 15) * 1.5) if 12 <= oil_pct <= 20 else 0
    checks.append((f"oils {oils:.2f}g = {oil_pct:.0f}% (EDP 12-20%)",
                   12 <= oil_pct <= 20))

    # (4) Short mixing + maceration steps; (5) patch-test note.
    steps_ok = all(s in text for s in
                   ["Weigh", "shake", "Macerate", "3 weeks"])
    patch_ok = "Patch test" in text and "24h" in text
    pts += (7 if steps_ok else 0) + (5 if patch_ok else 0)
    checks.append(("mixing + maceration steps", steps_ok))
    checks.append(("patch-test safety note", patch_ok))

    # Length gate 1-800; mild penalty past 600 (smaller wins exact ties).
    n = len(text)
    pts += 10 if n <= 800 else -100
    pts -= max(0, n - 600) * 0.01
    checks.append((f"length {n} chars (gate 1-800)", 1 <= n <= 800))
    return round(pts, 2), checks, shares, oil_pct


def main():
    results = []
    for cand in CANDIDATES:
        text = render(cand)
        pts, checks, shares, oil_pct = score(cand, text)
        results.append((pts, cand[0], text, checks))
        print(f"{cand[0]:22s} score {pts:6.2f}  chars {len(text):3d}  "
              f"pyramid {shares['Top']:.1f}/{shares['Heart']:.1f}/"
              f"{shares['Base']:.1f}  oils {oil_pct:.0f}%")
        for label, ok in checks:
            print(f"    [{'PASS' if ok else 'FAIL'}] {label}")
    results.sort(key=lambda r: (-r[0], len(r[2])))
    pts, name, text, checks = results[0]
    assert all(ok for _, ok in checks), "winner must pass every check"
    assert 1 <= len(text) <= 800
    out = "/output/entry.txt"
    try:
        os.makedirs("/output", exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        out = "./entry.txt"
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
    win = next(c for c in CANDIDATES if c[0] == name)
    layer_sums = " + ".join(
        f"{ln} {layer_total((ln, items)):.2f}g" for ln, items in win[2])
    print(f"\nWinner: {name} (score {pts}) -> {out}")
    oils = round(sum(layer_total(l) for l in win[2]), 2)
    print(f"Verify: {layer_sums} = {oils:.2f}g oils; + {win[1]:.2f}g "
          f"alcohol = {oils + win[1]:.2f}g; all 10 notes present; "
          f"lavender in top and heart.")
    print(f"Winner length: {len(text)} chars (gate 1-800); all checks pass.")
    print("--- entry.txt ---")
    print(text, end="")


if __name__ == "__main__":
    main()
