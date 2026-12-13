"""One-off: strip the dead ENTER GAME button from Dashboard.jsx.

The file contains mojibake from an earlier encoding pass, so an exact
string edit is not reliable from the shell. This locates the button by its
surrounding CSS class names and removes the whole block.
"""
import io
import os
import re
import sys

TARGET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "src", "pages", "Dashboard.jsx",
)


def main():
    with io.open(TARGET, encoding="utf-8") as fh:
        source = fh.read()

    # The block runs from the opening <button class="cc-hud-deck-enter"
    # to its matching </button>, immediately before the closing </div>.
    pattern = re.compile(
        r"\n\s*<button className=\"cc-hud-deck-enter\".*?</button>", re.S
    )
    matches = pattern.findall(source)
    if not matches:
        print("ENTER GAME button not found — nothing to do")
        return 0

    cleaned = pattern.sub("", source, count=1)

    with io.open(TARGET, "w", encoding="utf-8") as fh:
        fh.write(cleaned)

    print(f"removed {len(matches[0].strip())} chars (the ENTER GAME button)")
    print("remaining 'cc-hud-deck-enter' references:",
          cleaned.count("cc-hud-deck-enter"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
