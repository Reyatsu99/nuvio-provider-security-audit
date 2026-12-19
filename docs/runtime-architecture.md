# Current Nuvio plugin and runtime architecture

**Official source snapshot reviewed:** NuvioMobile commit 451f164b350b9d0151ae31ec078661b47876b1e6; NuvioTV commit 5192f2433ef083e7135bf02b4318f86fa02ad044. These are the exact source revisions reviewed for this note; rerun the scheduled source refresh for newer revisions.

## Two distinct integration models

### 1. HTTP add-ons

The official [Nuvio Add-on Protocol](https://nuvio.tv/docs/addon-protocol) describes the Stremio-compatible HTTP add-on model. It exposes resources such as catalogs, metadata and streams through HTTP endpoints and an add-on manifest.

### 2. Local JavaScript plugins / scraper repositories

The official mobile source also contains a separate plugin repository system. Its manifest model contains a top-level name/version and a non-empty scrapers array. Each scraper has fields such as id, name, version, filename, supportedTypes, enabled, formats and optional settings metadata.

The mobile implementation can be inspected at:
- [Plugin manifest parser](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/PluginManifestParser.kt)
- [Plugin models](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/commonMain/kotlin/com/nuvio/app/features/plugins/PluginModels.kt)
- [Plugin repository](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/PluginRepository.kt)

A scraper's JavaScript is wrapped in a module scope. The runtime calls module.exports.getStreams or globalThis.getStreams with TMDB ID, media type, season and episode. It parses an array of stream-like result objects.

## Runtime engine: current official source versus older community guide

The reviewed NuvioMobile full-build source uses QuickJS, not Hermes, for local scraper execution:
- [QuickJS runtime wrapper](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/runtime/js/JsRuntime.kt)
- [Plugin execution and result parsing](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/runtime/PluginRuntime.kt)
- [JavaScript bindings and polyfills](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/runtime/js/JsBindings.kt)

The community-maintained provider guide in onrcvndev/nuvio-providers describes a Hermes runtime and warns about Node.js versus in-app compatibility. That advice is useful as a general warning, but its engine claim does not match the reviewed current NuvioMobile full-build source. Treat engine-specific advice in third-party guides as version-sensitive.

## Platform/build availability

The reviewed mobile source has full-build plugin implementations, but the Android Play Store and iOS App Store source sets provide disabled/no-op plugin repositories. For example:
- [Android Play Store plugin implementation](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/androidPlaystore/kotlin/com/nuvio/app/features/plugins/PluginRepository.android.kt)
- [iOS App Store plugin implementation](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/iosAppStore/kotlin/com/nuvio/app/features/plugins/PluginRepository.ios.kt)

NuvioTV also separates full and Play Store plugin implementations:
- [NuvioTV full plugin runtime](https://github.com/NuvioMedia/NuvioTV/blob/5192f2433ef083e7135bf02b4318f86fa02ad044/app/src/full/java/com/nuvio/tv/core/plugin/PluginRuntime.kt)
- [NuvioTV Play Store plugin manager](https://github.com/NuvioMedia/NuvioTV/blob/5192f2433ef083e7135bf02b4318f86fa02ad044/app/src/playstore/java/com/nuvio/tv/core/plugin/PluginManager.kt)

Do not assume a plugin repository can be installed in every store build or platform. Verify the exact app package/build variant and version.

## Runtime capabilities and security boundary

The reviewed mobile runtime registers host bridges for:
- native fetch/network requests;
- URL handling;
- cryptographic helpers;
- DOM parsing;
- WebAssembly helpers;
- plugin settings and result callbacks.

The runtime defines a 60-second execution timeout and a maximum of 10 concurrent plugin executions in the reviewed source. The native fetch bridge performs HTTP requests and follows redirects by default unless the caller asks otherwise.

Security implication: a local plugin is executable code running inside the app's embedded JavaScript runtime, with access to host-provided capabilities. It is not equivalent to a passive metadata-only HTTP add-on. A repository manifest should therefore be treated as a code trust decision.

## Credential-storage note

The inspected full-build mobile source stores ordinary scraper settings in Android SharedPreferences and iOS NSUserDefaults, then exposes them to the plugin as SCRAPER_SETTINGS. The settings key is scraper-ID scoped, not profile-scoped, in the inspected storage methods. These settings should not be treated as a secure credential vault. See [the dedicated credential-storage finding](findings/plugin-settings-are-not-a-secret-vault.md) and open [NuvioMobile issue #3052](https://github.com/NuvioMedia/NuvioMobile/issues/3052), which proposes opt-in secure credential storage.

## Research/testing checklist

For every provider compatibility or security claim, record:
1. exact Nuvio platform, app version, and build variant;
2. exact provider repository commit and manifest;
3. JavaScript engine and host bridge implementation at that app revision;
4. whether the tested provider was run in the actual in-app Plugin Tester or only Node.js;
5. request destinations, redirects, headers and payload fields where observed;
6. execution timeout, cancellation and error behaviour;
7. exact source path and line range for the claim.

The automated research pipeline downloads source files as text only. It does not execute provider code, invoke provider endpoints, or certify providers as safe.
