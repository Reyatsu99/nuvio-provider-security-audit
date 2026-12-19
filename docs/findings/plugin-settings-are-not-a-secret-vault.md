# Plugin settings are not a secure credential vault

**Official source snapshot:** NuvioMobile commit 451f164b350b9d0151ae31ec078661b47876b1e6.
**Related open feature request:** [NuvioMobile #3052 — Secure, opt-in credential storage for native plugins](https://github.com/NuvioMedia/NuvioMobile/issues/3052).

## Confirmed source observations

1. The full Android implementation stores plugin settings in ordinary app SharedPreferences under the key settings_<scraperId>:
   [PluginPlatform.android.kt](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/androidFull/kotlin/com/nuvio/app/features/plugins/PluginPlatform.android.kt).

2. The full iOS implementation stores the same settings in NSUserDefaults:
   [PluginPlatform.ios.kt](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/iosFull/kotlin/com/nuvio/app/features/plugins/PluginPlatform.ios.kt).

3. The settings dialog saves the full JSON object through PluginStorage.saveScraperSettings. The settings key contains the scraper ID but not a profile ID. The corresponding load/save functions also accept no profile ID:
   [PluginSettingsDialog.kt](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/PluginSettingsDialog.kt).

4. The runtime loads the JSON settings and exposes them to the plugin as SCRAPER_SETTINGS:
   [PluginRuntime.kt](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/runtime/PluginRuntime.kt)
   and [JsBindings.kt](https://github.com/NuvioMedia/NuvioMobile/blob/451f164b350b9d0151ae31ec078661b47876b1e6/composeApp/src/fullCommonMain/kotlin/com/nuvio/app/features/plugins/runtime/js/JsBindings.kt).

5. The settings UI reads an isPassword property from a field definition, but the displayed text input in this source does not apply a password-specific visual transformation. Treat this as a UI disclosure issue to validate against the exact release build.

## Impact and confidence

**Confidence: high** for the storage APIs, global scraper-ID key shape, and JavaScript exposure described above. **Impact: moderate** if users place high-value API tokens or passwords in ordinary plugin settings.

This does not prove a remote attacker can read another app's private storage. Android app-private preferences and iOS app sandboxing still apply. The concern is that these settings are not implemented as a dedicated secure credential vault, are not profile-keyed in the inspected storage methods, and are passed to the corresponding plugin's JavaScript execution context. A plugin that receives a secret can also potentially log or transmit it through its host-provided capabilities.

The issue #3052 is a feature proposal, not evidence that secure storage has already shipped. It explicitly asks for opt-in secret fields, Keychain/Keystore-backed storage, profile/plugin isolation, consent, deletion, and keeping secrets out of normal settings JSON, logs, sync and exports.

## Recommendations

- Do not put high-value credentials in current scraper settings unless the exact app build's storage and data flows have been independently verified.
- Keep ordinary preferences separate from credentials.
- Implement platform secure storage with explicit user consent and plugin/profile scoping.
- Avoid exposing raw secrets to arbitrary plugin JavaScript where a host-mediated request/signing API would suffice.
- Redact plugin logs and exclude secrets from sync, export, crash reports and diagnostics.
- Mask password fields in the UI, but do not mistake visual masking for secure storage.
- Add tests for cross-profile isolation, plugin identity isolation, revocation, deletion, permission denial and failure paths.

This finding is about credential handling in the Nuvio full-build plugin system. It is not a claim that the Nuvio client itself is malicious.
