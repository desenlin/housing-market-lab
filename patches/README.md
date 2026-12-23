# Dependency security record

Reviewed December 22, 2026.

## December 21 dependency audit

The [scheduled audit at `dfff8b4`](https://github.com/desenlin/housing-market-lab/actions/runs/50923018781)
flagged Vite and semver. A fresh audit on December 22 also flagged es-toolkit.

| Package | Previous version | Updated version | Advisory |
| --- | --- | --- | --- |
| `vite` | 8.1.6 | 8.1.7 | [Critical, development server](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) |
| `semver` | 6.3.1 | 6.3.2 | [Moderate, range parsing](https://github.com/advisories/GHSA-rfgr-cjwv-66j6) |
| `semver` | 7.8.0 and 7.8.5 | 7.8.6 | [Moderate, range parsing](https://github.com/advisories/GHSA-rfgr-cjwv-66j6) |
| `es-toolkit` | 1.50.0 | 1.54.0 | [High, template compilation](https://github.com/advisories/GHSA-mc5p-3gj7-h877) |

The local Vite server listens on all interfaces. GitHub Pages serves the
static export from `dist/client`. The Vite patch keeps the project on 8.1
and brings in compatible Rolldown 1.1.8 bindings. The lockfile updates all
four semver copies and the es-toolkit dependency of Recharts within their
existing version ranges. The full audit still includes development dependencies
and fails on every moderate or higher finding.

## December 7 dependency audit

The [scheduled audit at `4e45443`](https://github.com/desenlin/housing-market-lab/actions/runs/47994303560)
reported seven moderate-or-higher affected package entries. The lockfile now
installs these official patched releases:

| Package | Previous version | Patched version |
| --- | --- | --- |
| `@cloudflare/vite-plugin` | 1.63.1 | 1.72.1 |
| `wrangler` | 4.149.0 | 4.171.0 |
| `miniflare` | 5.20261006.1-alpha | 5.20261201.0-beta |
| `ws` | 8.21.0 | 8.23.1 |
| `cross-spawn` | 7.1.0 | 7.1.2 |
| `minimatch` | 11.0.4 | 11.0.10 |
| `terser` | 5.47.1 | 5.51.4 |

- The coordinated [Cloudflare release](https://github.com/cloudflare/workers-sdk/releases/tag/wrangler%404.171.0)
  replaces the exact `ws` pins affected by
  [GHSA-37g9-w4hg-h9qr](https://github.com/advisories/GHSA-37g9-w4hg-h9qr).
  Updating the lockfile alone cannot replace those pins. The obsolete override
  for `miniflare@5.20261006.1-alpha` / `undici@7.30.1` is removed; the new
  toolchain includes `undici@7.30.2` directly.
- `cross-spawn@7.1.0`, installed by the December 1 fix, remains affected by
  [GHSA-w3gc-668g-rf8f](https://github.com/advisories/GHSA-w3gc-668g-rf8f).
  The patched 7.x line starts at 7.1.1; the lockfile selects 7.1.2.
- The existing Minimatch override now targets versions below 11.0.10. This
  resolves [quadratic compilation](https://github.com/advisories/GHSA-cf2h-pxjq-68xw),
  [incorrect escaping](https://github.com/advisories/GHSA-c859-jr93-m5j4),
  [cache memory exhaustion](https://github.com/advisories/GHSA-hqmv-qgp3-jx75),
  and the [low-severity cache poisoning advisory](https://github.com/advisories/GHSA-3924-r96c-gp9w)
  found by a fresh audit. The existing lint compatibility tests exercise the
  actual Next/TypeScript configuration with this override.
- Terser is updated within its supported 5.x dependency range to resolve
  [GHSA-6jpm-p5cq-9q44](https://github.com/advisories/GHSA-6jpm-p5cq-9q44).

No audit exceptions, dependency exclusions, or severity-threshold changes are
introduced. Verification uses a clean locked install, the full production and
development audit, lint, the static build and Node tests, Python tests, and
Chromium chart checks. The unfiltered audit report remains a workflow artifact.

## November 16 dependency audit

The scheduled audit at `22ff705` reported two affected package entries:

- [GHSA-mfr8-8qww-v76h](https://github.com/vercel/next.js/security/advisories/GHSA-mfr8-8qww-v76h):
  moderate information disclosure when a Next.js `use cache` function that reads
  root params is also called through `unstable_cache()`. Next.js 16.4.3 is in the
  affected range; 16.4.5 is the first patched version in this release line.
  Next.js and its ESLint config are updated together to the official 16.4.6 release.
- [GHSA-xqc2-xf4c-x3h3](https://github.com/react/react/security/advisories/GHSA-xqc2-xf4c-x3h3):
  critical remote code execution in React Server Components.
  `react-server-dom-webpack` is updated from 19.3.0 to the official patched
  19.3.1 release. Its peer dependencies require React and React DOM at least
  19.3.1; both are updated to 19.3.1 to keep the renderer and server-component
  package aligned.

The regenerated lockfile installs those patch releases. Existing scoped overrides and
the complete production/development audit remain in place, with no advisory
exceptions or threshold changes.

The public GitHub Pages workflow uploads only the static `dist/client` export;
it does not deploy a Next.js or React Server Components server. The application
also has no `use cache` / `unstable_cache()` nesting. Those public deployment
paths therefore do not expose the server-side conditions described by these
advisories. The dependency updates remove the affected versions from the build
and development toolchain before any future server deployment.

## November 2 dependency audit

The scheduled audit at `d81d241` reported 19 moderate affected package entries,
tracing to two advisories newly indexed since the previous successful audit:

- [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249):
  Minimatch pattern amplification, fixed in 11.0.1. A version-scoped override
  installs the official 11.0.4 release for requests resolving below 11.0.1.
- [GHSA-wx4j-mvgx-mqwp](https://github.com/advisories/GHSA-wx4j-mvgx-mqwp):
  Satori SVG escaping. An override scoped to `vinext@1.0.0-beta.9` installs
  `@vercel/og@1.0.3` and patched `satori@0.33.5`. The existing framework, React,
  and Vite versions are preserved. Remove this override when upgrading Vinext
  to a release that includes the patched image-rendering dependency.

Satori 0.33.5 itself pins `fflate@0.7.3`. A separate override scoped to this
Satori version installs the official 0.7.5 backport for
[GHSA-px8p-9vwx-vf98](https://github.com/advisories/GHSA-px8p-9vwx-vf98), avoiding
the ZIP64 parsing vulnerability introduced through that dependency update.

Minimatch 11 removes the older callable CommonJS export and `makeRe` API. The
override is validated against this repository's current flat ESLint configuration,
not a claim that every optional rule configuration in the older plugins is
compatible. The security workflow now exercises the actual lint configuration
on TSX fixtures: source/generated-file selection, a clean component, and React
hooks, accessibility, and TypeScript violations. The full repository lint and
site tests must also pass. Recheck these tests when changing lint configuration;
options in older plugins that call the removed APIs need an upstream plugin fix.
Remove the Minimatch override when its consumers adopt patched versions, and
the fflate override when Satori includes a patched release itself.

These changes replace installed dependencies; they add no advisory exceptions
and do not reduce the audit threshold or exclude development dependencies.

## October 26 dependency audit

The scheduled audit found eight affected package entries covering Next.js,
Vite, Zod, fast-uri, and the Undici dependency used by Cloudflare's local tools.
Next.js and its ESLint config are updated together to 16.4.3, Vite to 8.1.6,
Zod to 4.6.7, and fast-uri to a patched 3.x release in the lockfile. The app does
not import Zod directly; its ESLint consumer supports both Zod 3 and Zod 4.

The locked Cloudflare tooling pins `miniflare@5.20261006.1-alpha`, which in turn
pins vulnerable `undici@7.29.1`. A version-scoped npm override installs the
official [Undici 7.30.1 security release](https://github.com/nodejs/undici/releases/tag/v7.30.1)
under that exact Miniflare version. This changes the installed dependency; it is
not an audit exception. Remove the override when the Cloudflare tooling is
updated to a release that includes patched Undici. No major Cloudflare downgrade
or unrelated toolchain migration is required.

## Retired braces mitigation

GitHub [withdrew GHSA-vfj7-8cjw-p6xm](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm)
on October 23, 2026 because it was not a practically exploitable vulnerability.
The npm audit report no longer includes it. This is a withdrawal, not a new
patched braces release.

The local depth-limit patch, source-hash checks, postinstall hook, and temporary
exception were removed on October 26. The November 5 review deadline no longer
applies. The original patch remains recoverable in Git history. The audit still
checks all production and development dependencies, retains the raw report, and
fails for every reported moderate-or-higher finding, including this advisory if
it is reported again. Registry errors and malformed reports also fail.
