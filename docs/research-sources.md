# Nuvio research source register

**Last manually reviewed:** 2026-12-19. Automated refresh is scheduled every 12 hours. The latest directory records the last successful collection and source commit identifiers.

## Source hierarchy

### Official Nuvio project sources

| Source | Use | Trust classification |
|---|---|---|
| [Nuvio website](https://nuvio.tv) | Product, release and support links | Official |
| [Nuvio Add-on Protocol](https://nuvio.tv/docs/addon-protocol) | Stremio-compatible add-on manifest, resources and HTTP protocol | Official documentation |
| [NuvioMobile](https://github.com/NuvioMedia/NuvioMobile) | Official mobile client source, issues, commits and releases | Official source repository |
| [NuvioTV](https://github.com/NuvioMedia/NuvioTV) | Official Android TV client source, issues, commits and releases | Official source repository |

### Provider/plugin ecosystem sources

| Source | Use | Trust classification |
|---|---|---|
| [All-in-One-Nuvio](https://github.com/NuvioPlugin/All-in-One-Nuvio) | Main provider collection being audited | Third-party/community provider repository; not the official Nuvio client |
| [NuvioCommunity/plugins](https://github.com/NuvioCommunity/plugins) | Ecosystem directory and provider metadata discovery | Community directory; validate its upstream data and manifests |
| [onrcvndev/nuvio-providers](https://github.com/onrcvndev/nuvio-providers) | Provider development examples, build and runtime notes | Community-maintained reference; not official documentation |

### Reddit/community sources

| Community | Use | Caveat |
|---|---|---|
| [r/Nuvio](https://www.reddit.com/r/Nuvio/) | Official-client behaviour, UI, player and metadata reports | Published moderation rules prohibit scraper/provider troubleshooting. Do not use it to solicit or publish those discussions. |
| [r/nuvioaddons](https://www.reddit.com/r/nuvioaddons/) | Unofficial add-on/provider ecosystem reports | Unofficial community, not affiliated with Nuvio. Treat posts as unverified observations. |

Public RSS metadata is collected by scripts/collect_reddit.py. The collector does not log in, collect author profiles, fetch comments, or access private communities. Reddit availability and anonymous RSS throttling can vary; a failed feed is recorded rather than treated as an empty result.

## Important architecture distinction

Nuvio's official Add-on Protocol is the Stremio-compatible HTTP add-on model. Community provider repositories also describe a separate Nuvio plugin/scraper format with a manifest.json containing a scrapers array and JavaScript provider files. These are not interchangeable formats.

Before classifying a source as compatible, record:
- app platform and version;
- whether the installation is an add-on or a local plugin/provider;
- the manifest schema and runtime entry point;
- runtime engine and supported JavaScript APIs;
- whether a feature is available in the production build or only a development/debug build.

The community provider guide says providers run locally in React Native/Hermes and warns that Node.js success does not guarantee in-app compatibility. This is a useful test hypothesis, not a substitute for checking the current official client source and running an in-app test.

## Evidence labels

- official: published by the Nuvio project.
- community_reference: public community-maintained code/docs.
- community_report_unverified: user report; not independently reproduced.
- static_source_observation: directly visible in a pinned source revision.
- reproduced: independently reproduced with documented steps and environment.
- unknown: insufficient evidence.

Never promote a Reddit report to a confirmed defect without source-level or reproducible corroboration.
