# SPIFFE / SPIRE Workload Identity Guide

Learning notes on workload identity for AI agents on OpenShift: SPIFFE and SPIRE, Zero Trust Workload Identity Manager, OpenShell token grants, Keycloak and the MCP Gateway.

**Site:** https://rh-aiservices-bu.github.io/spiffe-spire-guide/

**Interactive version:** https://rh-aiservices-bu.github.io/spiffe-spire-guide/modules/main/_attachments/spiffe-spire-explained.html

## Chapters

1. SPIFFE & SPIRE for dummies
2. Zero Trust Workload Identity Manager on OpenShift
3. Sandbox -> OpenShell Gateway -> Keycloak
4. JWT-SVID anatomy
5. Keycloak, OpenShell and SPIRE interactions
6. MCP Gateway integration

## Build locally

```bash
npm install
npx antora generate site.yml
open www/index.html
```

## Diagrams

All nine diagrams share the style and the colours of `spiffe-spire-explained.html`, so the HTML
is the single source of truth for both. The pages have no dark mode, so both scripts resolve the
light `:root` values.

Four are drawn inline in the HTML and lifted out as files for the pages. Edit them in the HTML,
never in the SVG, then:

```bash
python3 -I scripts/extract_inline_svgs.py \
  content/modules/ROOT/assets/attachments/spiffe-spire-explained.html \
  content/modules/ROOT/images
```

The other five exist only on the pages and are drawn by a small generator:

```bash
python3 -I scripts/gen_page_svgs.py \
  content/modules/ROOT/assets/attachments/spiffe-spire-explained.html \
  content/modules/ROOT/images
```

It takes the HTML only to read the CSS. It also checks that every label fits its box and the
canvas, and exits non-zero with a `LAYOUT PROBLEMS` list if not. The `FIGURES` table at the top
of each script says which drawing goes to which file.

`diagrams/*.excalidraw`, `scripts/gen_excalidraw.py` and `scripts/excalidraw_to_svg.py` are the
old pipeline. Nothing on the pages uses them any more.

## Sources

Downloaded reference material lives in `sources/`, tracked in [sources/INDEX.md](sources/INDEX.md).

Not official documentation. Versions and status are as of 2026-11-20.
