"""Console script entrypoint for `warcraft-sound` (works via uvx, pipx, pip, or editable checkout)."""

from __future__ import annotations

import sys
from pathlib import Path


def _locate_bundle_root() -> Path:
    pkg_dir = Path(__file__).resolve().parent
    bundled = pkg_dir / "_bundle"
    if (bundled / "scripts" / "wrc_cli.py").is_file():
        return bundled
    # Editable / source checkout fallback: <repo>/src/warcraft_sound/cli.py -> <repo>
    repo_root = pkg_dir.parent.parent
    if (repo_root / "scripts" / "wrc_cli.py").is_file():
        return repo_root
    raise RuntimeError(f"Could not locate warcraft-research-complete scripts bundle next to {pkg_dir}")


def main(argv: list[str] | None = None) -> int:
    bundle_root = _locate_bundle_root()
    scripts_dir = str(bundle_root / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import wrc_cli  # type: ignore[import-not-found]

    return int(wrc_cli.main(argv))


if __name__ == "__main__":
    raise SystemExit(main())
