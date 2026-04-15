# EventsForMe

This project is managed with UV and pins `twikit==2.3.3`.

## Quickstart

```bash
uv sync
uv run python ensure_twikit_patch.py
uv run python twikit_poc.py
```

Run the patch script after `uv sync` or any dependency update to ensure the required twikit transaction patch is present.
