"""Cross-check the frontend API client against Django's URL configuration.

Finds any endpoint the frontend calls that Django does not serve, so the
proxy switch to port 8000 cannot produce runtime 404s.
"""
import os
import re

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from django.urls import get_resolver  # noqa: E402

CLIENT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "src", "api", "client.js",
)

# Paths in the client that intentionally do not hit /api/v1.
SKIP = {"/api/healthz/", "/api/v1/ws/"}


def resolver_paths():
    """Flatten Django's URL tree into concrete path patterns."""
    out = set()

    def walk(resolver, prefix=""):
        for p in resolver.url_patterns:
            if hasattr(p, "url_patterns"):
                walk(p, prefix + str(p.pattern))
            else:
                out.add(prefix + str(p.pattern))

    walk(get_resolver())
    return out


def normalise(pattern):
    """Turn a Django pattern into a regex the client paths can match."""
    parts = re.split(r"(<[^>]+>)", pattern)
    regex = "^"
    for part in parts:
        if part.startswith("<"):
            # Converter name may carry a regex suffix, e.g. <int:pk>.
            inner = part[1:-1]
            conv = inner.split(":", 1)[-1]
            if conv.startswith("int"):
                regex += r"\d+"
            elif conv.startswith("slug"):
                regex += r"[^/]+"
            elif conv.startswith("path"):
                regex += r".+"
            else:
                regex += r"[^/]+"
        else:
            regex += re.escape(part)
    return regex + "$"


def client_calls():
    """Extract every request() path expression from the API client."""
    src = open(CLIENT, encoding="utf-8").read()
    calls = []
    for m in re.finditer(r"request\(\s*([`'\"][^`'\"]+[`'\"])", src):
        expr = m.group(1)[1:-1]  # strip the quote/backtick
        # Calls like `${params ? `?${params}` : ''}` build a query string,
        # not a path segment; cut the expression at that ternary.
        expr = re.split(r"\$\{params", expr)[0]
        if expr:
            calls.append(expr)
    return calls


def to_regex(expr):
    """Turn a client path expression into a matcher regex.

    Client paths are written with a leading slash ("/worlds/") while the
    Django patterns have had the "api/v1/" prefix stripped, so the leading
    slash is dropped here to put both sides on the same footing.
    """
    expr = expr.lstrip("/")
    out = "^"
    i = 0
    while i < len(expr):
        if expr.startswith("${", i):
            depth = 1
            j = i + 2
            while j < len(expr) and depth:
                if expr[j] == "{":
                    depth += 1
                elif expr[j] == "}":
                    depth -= 1
                j += 1
            out += r"[^/]+"
            i = j
            continue
        out += re.escape(expr[i])
        i += 1
    # The client omits the trailing slash on a handful of routes.
    return out + r"/?$"


def main():
    # The client builds paths relative to /api/v1, so compare against the
    # game app's routes with the URLconf prefix stripped off.
    patterns = {p for p in resolver_paths() if p.startswith("api/v1/")}
    stripped = sorted(p[len("api/v1/"):] for p in patterns)
    calls = client_calls()
    missing, ok = [], 0

    print(f"Django /api/v1/ routes: {len(stripped)}")
    print(f"Client calls analysed  : {len(calls)}\n")

    for expr in calls:
        if expr in SKIP:
            continue
        base = expr.split("?")[0]  # routing never sees the query string
        rx = re.compile(to_regex(base))
        if any(rx.match(p) for p in stripped):
            ok += 1
        else:
            missing.append(expr)

    print(f"MATCHED : {ok}")
    print(f"MISSING : {len(missing)}\n")
    if missing:
        print("Endpoints the frontend calls that Django does NOT serve:")
        for m in sorted(set(missing)):
            print(f"  - {m}")
        return 1
    print("All frontend API calls resolve to a Django route.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
