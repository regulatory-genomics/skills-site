# skills-site

Publish a static Agent Skills directory, or render someone else's public discovery index. Requires Python 3.11+ and uv. No background service.

## Install skills from a published directory

[Browse Agentic Skills](https://lab.kaizhang.org/skills-site/) or [see all installation options](https://github.com/regulatory-genomics/agentic_skills#install-with-vercel-skills). Choose one installer:

```sh
# Vercel skills (Node.js 24 + npm)
npx skills@1.13.0 add https://lab.kaizhang.org/skills-site/ --skill research-paper-writing

# skm (project lock and reproducible installs)
skm add research-paper-writing --index https://lab.kaizhang.org/skills-site/
```

[Install skm](https://github.com/regulatory-genomics/skm). For your own site, substitute its full base URL, including any path prefix. The planned custom domain for the lab directory is `skills.kaizhang.org`.

## Build your own directory

```sh
uv run --frozen python -m skills_site build --source tests/fixtures --out dist --base-url http://127.0.0.1:8000/
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

In another terminal run `uv run python -m skills_site check --index dist/.well-known/agent-skills/index.json`. To build just the HTML, use `uv run python -m skills_site render --index https://developers.cloudflare.com/.well-known/agent-skills/index.json --out preview --base-url https://example.org/`.

[Format](docs/discovery.md) · [Action inputs](action.yml) · [Pages example](examples/pages.yml). Pin the Action to a reviewed release commit. Only upload `dist/`, including `.well-known`. Pass `--skm` to include skm commands. For the `skm` entry skill the placeholder `references/index.json` is rewritten with the site base during packaging.

Tests: `uv run --frozen python -m unittest discover -s tests`. With Node 24: `npm ci --ignore-scripts`, `node tests/interop.mjs`, `npx playwright install chromium`, `npm test`.
