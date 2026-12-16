"""Run pipelines by name:  uv run python -m pipelines.run [name ...]   (no names = all)."""

import importlib
import sys
import time

# Register each pipeline here: name -> module exposing run().
PIPELINES = {
    "nba_team_games": "pipelines.nba_team_games",
}


def main(names: list[str]) -> int:
    names = names or list(PIPELINES)
    unknown = [n for n in names if n not in PIPELINES]
    if unknown:
        print(f"Unknown pipeline(s): {', '.join(unknown)}. Known: {', '.join(PIPELINES)}")
        return 2

    failed = []
    for name in names:
        start = time.monotonic()
        try:
            importlib.import_module(PIPELINES[name]).run()
            print(f"[ok] {name} ({time.monotonic() - start:.1f}s)")
        except Exception as exc:  # keep going so one broken source doesn't block the rest
            print(f"[failed] {name}: {exc!r}")
            failed.append(name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
