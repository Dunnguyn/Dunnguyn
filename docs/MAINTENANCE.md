# Maintenance Guide

## Updating Personal Information

1. Edit `README.md` for copy, featured projects, skills, or research milestones.
2. Keep `config/profile.json` in sync with your verified public repositories and branding metadata.
3. Only link to verified public repositories; never include private patient data, internal research documents, or secrets.

## Regenerating Stats & 3D Contribution Garden Locally

```bash
python scripts/generate_assets.py
```

- Uses `GITHUB_TOKEN` (GraphQL API) when set, or falls back to GitHub's public REST API and contribution calendar.
- Validates XML before atomically replacing files in `assets/generated/`.

## Running Tests & Validation

```bash
python -m unittest discover -s tests -v
```

## Automated Workflows

- **Validate Profile** (`.github/workflows/validate-profile.yml`): Runs on pushes and pull requests to validate README asset paths, SVG XML syntax, Contribution Snake CSS hex colors, SHA-pinned Actions, Python syntax, unit tests, and basic secret scanning.
- **Update Profile Assets** (`.github/workflows/update-profile.yml`): Runs daily at `00:00 UTC` (`07:00 GMT+7`) and via manual `workflow_dispatch`. Uses paginated GitHub GraphQL/REST queries, preserves last-known-good SVGs on API/parse failure, and generates the Contribution Snake (`Platane/snk`) with URL-encoded `%23` hex colors, committing only when files actually change.
