# Reddit research snapshot — 2026-12-19

This is a manually curated snapshot from public Reddit search results reviewed on 2026-12-19. It supplements the automated collector in latest/reddit/. Reddit's anonymous feeds returned 404/429/403 from GitHub Actions during this run, so the workflow records feed errors instead of pretending the feed was empty.

Community posts are leads, not proof. Vote counts and dates are observations at search time and may change.

## r/nuvioaddons — unofficial community

### 2026-11-17 — All-in-One PlayIMDB source no longer available to one user
[Post: I need some help setting up my Nuvio a bit more](https://www.reddit.com/r/nuvioaddons/comments/1xysqsr/i_need_some_help_setting_up_my_nuvio_a_bit_more/)

A user reported that a PlayIMDB option they previously used from the All-in-One Nuvio plugin repository appeared to have been removed. The thread discusses alternatives, but does not establish why it was removed or whether the current upstream source still behaves that way. Correlate this with [All-in-One issue #64](https://github.com/NuvioPlugin/All-in-One-Nuvio/issues/64) and the current manifest before treating it as a confirmed regression.

### 2026-10-28 — Beginner setup guide and community resource list
[Post: A beginners guide to setting up Nuvio (FREE)](https://www.reddit.com/r/nuvioaddons/comments/1xhdjm4/a_beginners_guide_to_setting_up_nuvio_free/)

A high-engagement community post consolidates add-ons, plugins, custom posters and badges. Useful as a discovery index, but links and recommendations should be checked individually for current ownership, availability, permissions and legal status. It is not official Nuvio documentation.

### 2026-10-08 — CB Providers release and runtime compatibility claims
[Post: CB Providers release](https://www.reddit.com/r/nuvioaddons/comments/1x0wrz2/release_cb_providers_for_nuvio_29_highperformance/)

The author claims a 31-provider collection, ES2020 targeting, and fixes for Hermes-related syntax crashes. These are maintainer/community claims, not independent test results. The Hermes claim should not be generalized to current official builds: the NuvioMobile full-build source reviewed for this project uses QuickJS. Always pin the app build and source commit when comparing runtime compatibility.

## r/Nuvio — official-client community and moderation

### 2026-12-02 — Stable versus beta catalog/season listing discrepancy
[Post: Specific show listing not showing first season](https://www.reddit.com/r/Nuvio/comments/1ybdd6z/specific_show_listing_not_showing_first_season/)

The user reports an Android TV stable 1.1.1 installation listing only season 2 while another device on beta showed both seasons. Replies discuss catalog/metadata configuration. This is a user report, not a reproduced client defect; useful test dimensions are app version, catalog add-ons, metadata enrichment and profile/device configuration.

### 2026-09-27 — Subreddit moderation policy clarification
[Post: Moderation Update — Forks Not Allowed | Clarification on Addons](https://www.reddit.com/r/Nuvio/comments/1wrsdct/moderation_update_forks_not_allowed_clarification/)

Moderators state that r/Nuvio welcomes metadata, subtitle and BYOC catalog discussions, but prohibits third-party stream-scraper, torrent, pirate IPTV and debrid troubleshooting. The post directs third-party scraper/add-on discussions to r/nuvioaddons and unofficial client forks to r/NuvioForks. Respect this boundary: use r/Nuvio for official client/player/catalog topics only.

## Research takeaways

1. Separate app/client defects from provider-repository defects. Record the platform, exact Nuvio version/build, metadata source and provider commit.
2. Do not treat a provider maintainer's “verified” or “working” label as independent runtime validation.
3. Reconcile community claims about Hermes with the official QuickJS implementation in the current full-build mobile source.
4. Keep Reddit evidence labeled community_report_unverified until corroborated by official source, a pinned code revision or reproducible testing.
5. Automated Reddit collection is currently best-effort. GitHub Actions receives 404/429/403 from Reddit feed endpoints; use the links above for manual review until a permitted, reliable public feed is available.

## Source URLs

- https://www.reddit.com/r/nuvioaddons/comments/1xysqsr/i_need_some_help_setting_up_my_nuvio_a_bit_more/
- https://www.reddit.com/r/nuvioaddons/comments/1xhdjm4/a_beginners_guide_to_setting_up_nuvio_free/
- https://www.reddit.com/r/nuvioaddons/comments/1x0wrz2/release_cb_providers_for_nuvio_29_highperformance/
- https://www.reddit.com/r/Nuvio/comments/1ybdd6z/specific_show_listing_not_showing_first_season/
- https://www.reddit.com/r/Nuvio/comments/1wrsdct/moderation_update_forks_not_allowed_clarification/
