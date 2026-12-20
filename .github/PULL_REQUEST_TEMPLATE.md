## Summary

- What does this PR change?

## Checklist

- [ ] No Blizzard audio binaries are committed to Git (URLs + SHA-256 in `scripts/catalog.json` only).
- [ ] All URLs in `scripts/catalog.json` are pinned to immutable 40-character commit SHAs.
- [ ] `python3 -m unittest discover -s tests -v` passes.
- [ ] `shellcheck scripts/*.sh` passes with 0 warnings.
- [ ] `README.md`, `docs/README.ru.md`, and `docs/README.zh-cn.md` updated if languages/options changed.
