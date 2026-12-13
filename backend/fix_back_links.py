"""
One-off: repoint back-links in the specialized screens.

Technology, Market and Battle still navigated to routes that no longer
exist (/dashboard, /military), so those links 404'd or bounced to the HQ.
This rewires them to the player's own country lobby via useMyCountry.
"""
import io
import os
import re
import sys

FRONTEND = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend"
)

EDITS = {
    "src/pages/Technology.jsx": [
        (
            "import { useNavigate } from 'react-router-dom'",
            "import { useNavigate } from 'react-router-dom'\nimport { useMyCountry } from '../hooks/useMyCountry'",
        ),
        (
            "navigate('/dashboard')",
            "navigate(backTo)",
        ),
        (
            "const navigate = useNavigate()",
            "const navigate = useNavigate()\n    // Specialized screens return to the map, not to a removed /dashboard.\n    const { backTo } = useMyCountry()",
        ),
    ],
    "src/pages/Market.jsx": [
        (
            "import { useNavigate } from 'react-router-dom'",
            "import { useNavigate } from 'react-router-dom'\nimport { useMyCountry } from '../hooks/useMyCountry'",
        ),
        ("navigate('/dashboard')", "navigate(backTo)"),
        (
            "const navigate = useNavigate()",
            "const navigate = useNavigate()\n    const { backTo } = useMyCountry()",
        ),
    ],
    "src/pages/Battle.jsx": [
        (
            "import { useNavigate } from 'react-router-dom'",
            "import { useNavigate } from 'react-router-dom'\nimport { useMyCountry } from '../hooks/useMyCountry'",
        ),
        # /military was folded into the map overlay and no longer exists.
        ("navigate('/military')", "navigate(backTo)"),
        (
            "const navigate = useNavigate()",
            "const navigate = useNavigate()\n    const { backTo } = useMyCountry()",
        ),
    ],
    "src/pages/Diplomacy.jsx": [
        (
            "import { useNavigate } from 'react-router-dom';",
            "import { useNavigate } from 'react-router-dom';\nimport { useMyCountry } from '../hooks/useMyCountry';",
        ),
        ("navigate('/worlds')", "navigate(backTo)"),
        (
            "const navigate = useNavigate();",
            "const navigate = useNavigate();\n    const { backTo } = useMyCountry();",
        ),
    ],
    "src/pages/Profile.jsx": [
        (
            "import { useNavigate } from 'react-router-dom'",
            "import { useNavigate } from 'react-router-dom'\nimport { useMyCountry } from '../hooks/useMyCountry'",
        ),
        ("navigate('/worlds')", "navigate(backTo)"),
        (
            "const navigate = useNavigate()",
            "const navigate = useNavigate()\n    const { backTo } = useMyCountry()",
        ),
    ],
}


def main():
    failures = []
    for rel, pairs in EDITS.items():
        path = os.path.join(FRONTEND, rel)
        if not os.path.exists(path):
            failures.append(f"{rel}: file missing")
            continue
        with io.open(path, encoding="utf-8") as fh:
            src = fh.read()
        for old, new in pairs:
            if old not in src:
                failures.append(f"{rel}: pattern not found -> {old[:50]}")
                continue
            src = src.replace(old, new, 1)
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(src)
        print(f"  patched {rel}")

    if failures:
        print("\nFAILED:")
        for f in failures:
            print("  - " + f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
