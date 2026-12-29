# skills-site

Publish a static Agent Skills directory, or render someone else's public discovery index. Requires Python 3.11+ and uv. No background service.

```sh
uv run --frozen python -m skills_site build --source tests/fixtures --out dist --base-url http://127.0.0.1:8000/
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

In another terminal run `uv run python -m skills_site check --index dist/.well-known/agent-skills/index.json`. To build just the HTML, use `uv run python -m skills_site render --index https://developers.cloudflare.com/.well-known/agent-skills/index.json --out preview --base-url https://example.org/`.

[Format](docs/discovery.md) · [Action inputs](action.yml) · [Pages example](examples/pages.yml). Pin the Action to a reviewed release commit. Only upload `dist/`, including `.well-known`. Pass `--skm` to include skm commands. For the `skm` entry skill the placeholder `references/index.json` is rewritten with the site base during packaging.

Tests: `uv run --frozen python -m unittest discover -s tests`. With Node 24: `npm ci --ignore-scripts`, `node tests/interop.mjs`, `npx playwright install chromium`, `npm test`.
