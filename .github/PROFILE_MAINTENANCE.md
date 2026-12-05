# Profile statistics maintenance

## Data scope

The owner selected every owned public and private repository, including forks and Jupyter Notebook files. The authenticated `/user/repos?affiliation=owner&visibility=all` inventory is paginated. Its public/private counts must match the authenticated account's reported counts before any snapshot is replaced. Every repository language request must succeed.

`stats/profile-data.json` schema 2 stores all-repository language and account aggregates. The `repositories` array contains public rows only. Private names, URLs and per-repository records are discarded from the publishable data. `repository_coverage` records fetched and expected counts, completed language requests and the selected inclusion rules.

Language percentages use GitHub Linguist byte counts, including Jupyter Notebook. Notebook files may contain saved outputs. Contributions use the visible GitHub profile calendar; streaks and active days cover the displayed 365-day interval. The longest streak date range is taken from that interval. Current streaks can end today or yesterday.

## Local refresh

Python 3.10+, standard library only:

```bash
python scripts/refresh_features.py --git-credentials
```

This uses the existing Git credential helper without printing or persisting the credential. Alternatively, supply an authenticated account token in `GH_TOKEN` and run `python scripts/refresh_features.py`.

Rebuild from a saved redacted snapshot without network access:

```bash
python scripts/refresh_features.py --from-snapshot
python scripts/verify_features.py
```

## Scheduled refresh

`generate-stats.yml` uses repository secret `PROFILE_STATS_TOKEN` when present, otherwise the existing `METRICS_TOKEN`, with read access to the owner's full repository inventory and language metadata. The profile repository's built-in `github.token` does not grant that coverage. Publication reuses the existing `METRICS_TOKEN`; no credential value was copied or added by this task. An unavailable token or incomplete repository inventory fails the refresh while preserving the existing assets.

The full statistics workflow also generates the 3D calendar from the same snapshot. The former independent 3D workflow is consolidated to avoid duplicate commits and mismatched snapshots. The Snake workflow keeps its separate output branch. Publication verifies the deployed workflow run separately from local checks.

## Visuals

The black Gemini hero and compact icon badges are unchanged. Statistics use white surfaces, black headings, slate labels and consistent alignment. Desktop/mobile SVG pairs cover the overview, languages and Star History. Contribution views are the Snake animation and 3D calendar, with a single native-text streak summary. The ordinary annual and recent heatmaps are not embedded in the README.

## GitHub API references

- https://docs.github.com/en/rest/repos/repos#list-repositories-for-the-authenticated-user
- https://docs.github.com/en/rest/repos/repos#list-repository-languages

## Star timestamps

Full refresh also reads the selected high-star public repositories’ current stargazers with the `application/vnd.github.star+json` response. `stats/star-events.json` stores only `starred_at` timestamps and project metadata, without stargazer identities. The hand-drawn chart accumulates these timestamps, including the retained stargazers before the displayed window as its baseline. This source does not record historical unstars. `stats/star-snapshots.json` remains a separate saved-snapshot record.

## Hand-drawn chart

`scripts/sketch_stars.py` renders the reference-led Star History chart, with outlined Kalam lettering, pencil-like black axes, an in-plot legend and colored point-marked lines. Axis/legend contours receive the hand-drawn variation; source data coordinates stay unchanged. The 95 ASCII glyph outlines are bundled in `assets/fonts/handdrawn-glyphs.json`; runtime generation remains Python-standard-library only. The unmodified source font and SIL OFL license are retained. No external font requests or Star History service are needed.

## Selected high-star projects

`STAR_HISTORY_REPOS` configures the public repositories in the chart, separately from `STAR_REPOS` and `project-scope.json`, which describe the featured work. This revision chooses five from the current ranking and prioritizes related research projects among the repositories tied at 6 stars. The date axis now spans from the earliest selected repository creation through capture time. The plotted source remains current stargazers accumulated by their starred_at timestamps, not a complete historical unstar log.

The same refresh also updates the native README streak summary. README-only commits do not trigger the statistics workflow, so generated summary updates do not start a second refresh. Scheduled and manual runs remain available.
