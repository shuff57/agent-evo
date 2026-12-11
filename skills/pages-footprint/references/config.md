# r2-media.json

Put it at the repo root. `scripts/r2_media.py` finds it from any subfolder.

```json
{
  "bucket": "my-site-media",
  "site": "https://example.com",
  "deploy_dir": "docs",
  "manifest": "r2-media-manifest.json",
  "served": [
    "docs/**/audio/**/*.mp3",
    "docs/**/decks/*.pdf",
    "docs/**/decks/*.pptx",
    "docs/images/*.mp4"
  ],
  "archived": [
    "projects/**/review/**/*.png",
    "projects/**/review/**/*.jpg"
  ],
  "budget_gb": {"warn": 8, "fail": 9.5}
}
```

| Field | Meaning |
|---|---|
| `bucket` | R2 bucket name (create it: `wrangler r2 bucket create <name>`). One bucket for everything is simplest. |
| `site` | Public origin that serves `served` files; `pull` downloads from it with no login. |
| `deploy_dir` | The folder Pages uploads. A `served` file's key is its path inside this folder, so its R2 key equals its URL path. |
| `manifest` | Committed JSON, `{key: {"sha256", "bytes", "parts"?, "same_as"?}}`. The source of truth for what R2 holds. `same_as` (archived keys only) names the key whose object holds these bytes; nothing was uploaded under this key. |
| `served` | Globs (repo-relative, `**/` = any folders) of files readers fetch. They go in R2 at their URL path and the middleware serves them. |
| `archived` | Globs of files nobody serves (review evidence, renders kept for reuse). Key `archive/<repo path>`. Pulling needs the Cloudflare login. For tens of thousands of tiny files, bundle each folder into one tar first (one object instead of thousands). |
| `budget_gb` | Warn and fail lines for `usage` and the storage test. R2 Free is 10 GB-month of storage. Egress is free. |

**.gitignore:** `python3 r2_media.py gitignore >> .gitignore`. Keep it in the same commit as the `git rm --cached`.

**Build step:** the Pages build command must delete any `served` file that is still on disk in the build checkout,
so stale copies aren't uploaded, and then run the dedupe. See SKILL.md step 6. Write it in POSIX `sh`
and guard the Python call: if `python3` is missing, the copies stay in the upload, which is correct, just bigger.
