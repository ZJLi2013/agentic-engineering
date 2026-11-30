# Contributing

[中文](CONTRIBUTING.md)

**Suggestions for new entries and corrections to translations or key points are welcome. All changes land on `main` through a pull request; nobody pushes to `main` directly.** This applies to people and agents alike.

## Suggest an entry

Open an Issue with the link, or open a PR if you want to write it up yourself. An entry is a topic directory with one `README.md`; see [potato/README.md](potato/README.md) for an example:

- The title states the core takeaway, not the original title.
- Metadata: original link, author and source, publication date, date added, tags. For video, list the key timestamp separately and strip `t=` from the link.
- Key points: in your own words, one judgment per point; mark figures that are the speaker's own claims.
- Limits: which conclusions are not independently verified.
- Add one line under "Topics" in the root [README](en.md).

## Not accepted

- Third-party full texts, full translations and transcripts. Key points, short quotes and the original link only. Translations already under `cs146s/` are handled by the takedown note in its README.
- `.env`, API keys, local caches and generated audio (covered by `.gitignore`).

## Workflow

1. Branch from the latest `main`: `git switch main && git pull --ff-only && git switch -c <type>/<slug>`.
2. Commit only the files this change touches.
3. If you changed `tools/` or `llmprovider/`, run `python -m pytest tests -q` before committing; it must exit 0.
4. `git push -u origin <branch>`, then `gh pr create`. The PR body covers what changed, why, evidence (commands and results), and AI involvement (tool, extent, whether you reviewed it).
5. The maintainer merges; delete the local and remote branches afterwards.

## Style

- The commit subject states what is true after the change, in English, following the existing `git log`.
- Lead with the conclusion, then the evidence; do not retell the source.

## License

By contributing you agree that code is released under [MIT](LICENSE) and original written content under [CC BY 4.0](LICENSE-CONTENT).
