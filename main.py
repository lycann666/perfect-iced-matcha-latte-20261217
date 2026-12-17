#!/usr/bin/env python3
"""Write one short iced matcha latte recipe, in grams.

The program holds a single recipe (385 characters), checks it against the
entry gate (UTF-8 text of 1-500 characters, not only whitespace) and the
judge brief (ceremonial matcha, water, milk and sweetener with gram
quantities, whisking before pouring/layering, and exactly one tip
stating 75°C), writes it
to entry.txt in the output directory, then reads the bytes back to prove
the file contains exactly the recipe -- no trailing newline, nothing extra.
"""

import os
import re
import sys
from pathlib import Path

RECIPE = (
    "Iced Matcha Latte (1 glass): Sift 4g ceremonial matcha into a bowl, "
    "add 60g water at 75°C, and whisk briskly in an M shape for 20 seconds "
    "until smooth and frothy, then stir in 12g sweetener (honey). Fill a "
    "glass with 100g ice and 180g cold whole milk; slowly pour the matcha "
    "over the ice so it layers on top. Tip: whisk at 75°C, not boiling"
    "—hotter water makes ceremonial matcha bitter."
)


def check_gate(text):
    """Return a list of gate/judge-brief violations for the recipe."""
    problems = []
    if not 1 <= len(text) <= 500:
        problems.append(f"length {len(text)} is outside 1-500 characters")
    if not text.strip():
        problems.append("recipe is only whitespace")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        problems.append(f"recipe is not encodable as UTF-8: {exc}")
    lowered = text.lower()
    for required in ("ceremonial matcha", "water", "milk", "sweetener",
                     "whisk", "layer"):
        if required not in lowered:
            problems.append(f'recipe does not mention "{required}"')
    gram_quantities = re.findall(r"\d+g\b", text)
    if len(gram_quantities) < 4:
        problems.append(
            f"only {len(gram_quantities)} gram quantities, need at least 4")
    if text.count("Tip:") != 1:
        problems.append("recipe must carry exactly one labelled tip")
    # The tip must state the water temperature explicitly, so the
    # temperature guidance survives any future edit of the recipe text.
    tip = text.split("Tip:", 1)[1] if "Tip:" in text else ""
    if "75°C" not in text or "75°C" not in tip:
        problems.append('recipe tip must state the temperature "75°C"')
    # Whisking must come before pouring/layering: the matcha is whisked
    # smooth first, only then poured over the milk to form the layer.
    whisk_at = lowered.find("whisk")
    pour_at = lowered.find("pour")
    if pour_at == -1:
        problems.append('recipe does not mention "pour"')
    elif whisk_at == -1 or whisk_at >= pour_at:
        problems.append('"whisk" must appear before "pour"')
    return problems


def pick_output_dir():
    """Choose where entry.txt goes, preferring the harness location."""
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return Path(env_dir)
    root_output = Path("/output")
    if root_output.is_dir() and os.access(root_output, os.W_OK):
        return root_output
    # Local fallback: an output/ folder beside this script.
    return Path(__file__).resolve().parent / "output"


def main():
    problems = check_gate(RECIPE)
    if problems:
        for problem in problems:
            print(f"gate check failed: {problem}", file=sys.stderr)
        return 1

    payload = RECIPE.encode("utf-8")
    out_dir = pick_output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    target.write_bytes(payload)

    # Round-trip: the bytes on disk must match the payload exactly.
    written = target.read_bytes()
    if written != payload:
        print("round-trip check failed: file bytes differ from the recipe",
              file=sys.stderr)
        return 1
    if written.decode("utf-8") != RECIPE:
        print("round-trip check failed: decoded text differs from the recipe",
              file=sys.stderr)
        return 1

    print(f"wrote {len(RECIPE)} characters to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
