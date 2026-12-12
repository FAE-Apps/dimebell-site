# Dimebell platform limits and device test checklist

Source of truth for the README, in-app "Why we check" help, and QA. It follows
`docs/consults/platform-alarms.md` and DECISIONS D10, D11 and D16. Code is in `modules/dimebell-alarm`,
`plugins/withDimebellAlarm.js` and `src/native/`.

**Status:** the Swift and Kotlin code has **not been compiled or run**, because this build sandbox has no Xcode or Android SDK. Every `DEVICE-VERIFY` comment in the native code is listed in §4. Each one must pass on real hardware before charges go live.

---

## 1. What each platform can do

| | iPhone (iOS 26+) | Android 8+ | Web / Expo Go |
|---|---|---|---|
| Alarm engine | AlarmKit (system alarm) | `AlarmManager.setAlarmClock` + our ringing service | JS simulation (demo only) |
| Rings when the app is closed | ✅ Yes, the system schedules it | ✅ Yes, unless the app is force-stopped or killed by aggressive battery settings | ❌ |
| Rings on Silent / Vibrate | ✅ Yes | ✅ Yes (uses the alarm volume, not the ringer) | ❌ |
| Rings through Focus / Do Not Disturb | ✅ Yes | ✅ If "Alarms" are allowed in DND/Modes (the default). The readiness check flags it if not | ❌ |
| Ringing screen | System AlarmKit UI (Lock Screen, Dynamic Island, StandBy, Apple Watch). We set the title, button text and tint only | Our full-screen activity (A4), shown over the lock screen | — |
| App can read the alarm volume | ❌ No API | ✅ `STREAM_ALARM` | ❌ |
| App can raise the volume | ❌ iOS controls loudness | ✅ Raised to your chosen minimum while ringing, then restored. Some OEMs clamp this | ❌ |
| How long it rings | Until you stop or snooze. The system default sound loops; iOS sets any hard limit (unverified) | Until you stop or snooze, max 15 min, then logged as `timeout` (unattended) | — |
| Snooze | 10 min (AlarmKit countdown, `postAlert = 600`) | 10 min (re-armed with `setAlarmClock`) | 10 min (simulated) |
| Survives reboot | ✅ | ✅ Re-armed at boot, before first unlock if direct boot works (§4) | — |
| Ring evidence for charges | Stop/Snooze App Intents write to the App Group log. The `alarmUpdates` observer is a backup. Ring time is inferred as the scheduled time when only a Stop/Snooze is seen (see §3) | The service logs `ring` only when audio is playing on a non-muted alarm stream, otherwise `ring_failed` (no ring evidence for that occurrence, so no charge), plus `stop`/`snooze`/`timeout` | Never counts |
| Custom alarm sounds | ❌ Not in M1 (reports of custom sounds playing only once) | ❌ Not in M1 (uses the default alarm sound) | — |
| Detects phone use at night | ❌ Not in v1 | ❌ Not in v1 | ❌ |
| Charges possible | ✅ | ✅ | ❌ Demo only |

`app.config.ts → extra.features[platform]` mirrors this table so the UI can branch without hardcoding.

## 2. Readiness check rows (`runReadinessCheck()`)

`status`: `pass | fail | unknown | not_applicable`. **Required** rows block charges when they are not `pass`. A failing non-required row shows as "Worth a look". Use `toDomainChecks(rows)` to feed `buildReadiness()`. N/A rows are dropped, and `unknown` counts as not ok, so we never charge when we're unsure.

| Row id | iOS | Android | Fix (`openFix(id)`) |
|---|---|---|---|
| `alarm_permission` | AlarmKit `authorizationState`. Required | Exact alarms allowed (`canScheduleExactAlarms`). Required | iOS: system prompt if not yet asked, otherwise app Settings. Android: Alarms & reminders page |
| `notifications` | Notification settings. Not required (AlarmKit doesn't need them) | Notifications on **and** "Alarm" channel not blocked. Required | Prompt if allowed, otherwise notification settings |
| `exact_alarm` | N/A | Permission, plus: the OS's next alarm clock is ours at the expected time (when `expectedNextFireAt` is passed). If another app's alarm is earlier we can't see ours, so the row is `unknown`, not `fail` | Alarms & reminders page. If the permission is fine, call `scheduleAll()` again |
| `full_screen` | N/A (system UI) | `canUseFullScreenIntent()`. Required | Full-screen intent settings (Android 14+) |
| `battery` | N/A | Not ignoring battery optimizations = warning. Background-restricted = required failure | Battery-optimization exemption request |
| `alarm_volume` | `unknown` until the user taps "My volume is up" (`iosVolumeAttested`). Required | Alarm stream ≥ floor (default 50%) and > 0. Required. `detail.percent` is set | iOS: `show_help`. Android: raise to the floor (only after the user agreed) |
| `dnd` | N/A | Interruption filter / policy allows alarms. Required | DND / Modes settings |
| `silent_switch_note` | Always `pass`, informational ("rings through Silent and Focus") | N/A | `show_help` |
| `test_ring` | Passed within 7 days and after the last app/OS upgrade. Required | same | Starts a 10-second test ring |

With no native module (web, Expo Go), every row is `unknown` and not fixable, so a simulated night is never accountable.

## 3. Event log and how it maps to the domain

Native events are `{eventId, alarmId, type: ring|ring_failed|snooze|stop|timeout, at, source, isTest}`. `syncEvents(alarms, tz)` returns domain `RingEvent`s:

- Each event is matched to its occurrence (the latest scheduled time at or before the event, within 12 h). Events for deleted alarms come back as `unmatched: true`.
- `timeout` → `unattended`.
- `ring_failed` (Android: fired, but no audio) has no domain type. Every `ring`/`unattended` on that occurrence is dropped and no ring is inferred, so it evaluates `not_verified` (no charge), even if a later snooze re-ring played. A test ring with `ring_failed` does not pass the `test_ring` row. In-app Stop/Snooze → `source: 'app'`, everything else → `'native'`.
- iOS: an `observer` report is dropped when the intent reported the same thing, and only one stop is kept per occurrence.
- **iOS ring inference.** The app usually isn't running when AlarmKit fires, so nothing sees it alert. A Stop or Snooze from the system UI proves it alerted (consult §4). If an occurrence has a Stop/Snooze but no `ring`, we add `ring` at the scheduled time with `inferred: true`. AlarmKit fires on time, but **the product owner should confirm this rule**: it affects the $1 late fee timing. With no Stop/Snooze at all there is no evidence: `not_verified`, no charge.
- Test-ring events (`isTest`, ids starting with `test-`) are returned separately and never become RingEvents.
- The log is not cleared on read. After persisting, call `ackEvents(result.cursor)`.

## 4. Must verify on a device (the code is written but unproven)

iOS:
1. Swift compiles against the iOS 26 SDK: the `AlarmPresentation.Alert` initializer labels, `AlarmManager.AlarmConfiguration` init, optional `Alarm.schedule`, `Alarm.CountdownDuration(preAlert:postAlert:)`.
2. The Stop/Snooze **App Intents run** with the app force-quit, the phone locked, and from Apple Watch. They live in a static CocoaPods framework and are exposed via `DimebellAlarmIntentsPackage`. If iOS doesn't discover them, move `DimebellAlarmIntents.swift` into the app target (a config plugin step). The `alarmUpdates` observer is the backup.
3. Whether AlarmKit runs the `secondaryIntent` for `.countdown` (snooze) behavior.
3a. In-app Stop/Snooze (`stop()`/`snooze()` in the module) call `AlarmManager.stop`/`countdown` first and log only on success. Confirm both throw (not silently no-op) for an alarm that isn't alerting, so no event is written.
4. **Widget extension:** AlarmKit "may unexpectedly dismiss alarms" without one when using countdown (snooze). Wired: sources in `targets/alarm-widget` (Swift + `expo-target.config.js` + `Info.plist`), built by `@bacons/apple-targets` (in `app.config.ts` plugins); `widgetExtensionConfigured: true`. A local `expo prebuild -p ios --clean` (2026-12-11) generated the `DimebellAlarmWidget` app-extension target (`com.faeapps.dimebell.DimebellAlarmWidget`, iOS 26.0, embedded in the app) with the App Group `group.com.faeapps.dimebell` on both targets. DEVICE-VERIFY: it compiles, the snoozed Live Activity shows on the Lock Screen / Dynamic Island, and alarms are no longer dismissed during the countdown. Set `ios.appleTeamId` in app.config.ts (the plugin warns that signing may fail without it) and add the group to the widget's provisioning profile.
5. The default sound loops for at least 15 min (time it). Record the actual behavior.
6. App Group defaults (`group.com.faeapps.dimebell`) are shared between the app and intents. The provisioning profile must include the group.

Android:
1. Kotlin compiles (Expo Modules classic DSL, `ServiceCompat.startForeground` with `FOREGROUND_SERVICE_TYPE_SYSTEM_EXEMPTED`).
2. The `systemExempted` FGS starts from the `setAlarmClock` receiver on Android 14, 15 and 16 (Pixel, Samsung, Xiaomi). Fallback if refused: `mediaPlayback` type (edit the plugin + service).
3. The full-screen activity shows over the lock screen, and Stop works **without unlocking**.
4. `setStreamVolume(STREAM_ALARM)` raises the volume on each OEM, and the level is restored after Stop/Snooze/timeout.
5. **Direct boot:** after a reboot without unlocking, the alarm re-arms and rings. `directBootAware` makes React Native's `MainApplication.onCreate` run before unlock. If it crashes, set `directBoot: false` in the plugin options; alarms then re-arm at first unlock.
6. DND detection under Android 15 "Modes" (a custom mode that blocks alarms).
7. The 15-minute timeout logs `timeout` and stops audio.
7a. **Silent ring:** with the default alarm sound missing/unreadable, or the alarm stream at 0%, the service logs `ring_failed` (not `ring`) and the night ends "not verified". Confirm `MediaPlayer.isPlaying` is true right after `start()` on each OEM, so normal rings still log `ring`. Rings after 8 h of Doze idle and with battery saver on.

## 5. Device test checklist (run per release, record the device + OS)

| # | Test | iOS | Android | Pass when |
|---|---|---|---|---|
| 1 | Fresh install → readiness check | ☐ | ☐ | Rows match §2; every Fix button opens the right page |
| 2 | Test ring (10 s), screen locked | ☐ | ☐ | Rings; Stop logs `stop` for `test-…`; row turns Ready |
| 3 | Alarm 2 min out, app force-quit | ☐ | ☐ | Rings; Stop logged with app closed (`intent` / `activity`) |
| 4 | Silent switch on + Sleep Focus / DND on | ☐ | ☐ | Rings (Android: with DND allowing alarms) |
| 5 | Snooze → re-rings at +10 min → Stop | ☐ | ☐ | Events: ring, snooze, ring, stop on one occurrence |
| 6 | Snooze → "Stop now" in app during countdown | ☐ | ☐ | `stop` (source app), no re-ring |
| 7 | Leave ringing | ☐ (time it) | ☐ | Android: stops at 15 min with `timeout`. iOS: record what happens |
| 8 | Reboot, don't unlock, alarm 5 min out | ☐ | ☐ | Rings |
| 9 | Change time zone; change clock manually | ☐ | ☐ | Alarm follows the local wall clock (re-armed by the time-change receiver) |
| 10 | Alarm volume 0% (Android) | — | ☐ | Row fails; at ring time it's raised to the floor, then restored |
| 11 | Revoke each permission at night, then open the app from the bedtime reminder (tap it with the app killed, and with it in the background) | ☐ | ☐ | The check runs on every open (cold or warm); one in the hour before bedtime is recorded as that night's bedtime check, and a failing one turns charges off until fixed; if no check runs in the 36 h before the ring, that alarm has no charges |
| 12 | Apple Watch: Stop from the wrist | ☐ | — | `stop` logged |
| 13 | Two alarms 1 min apart | ☐ | ☐ | Both logged; no crash |
| 14 | 8 h overnight idle (Doze), battery saver on | ☐ | ☐ | Rings on time |
| 15 | Web build | — | — | App runs, readiness shows all `unknown`, no charges |

## 6. Store paperwork the code depends on

- **Google Play:** declare `USE_EXACT_ALARM` (core function: alarm clock), the full-screen intent declaration (alarm app), the FGS `systemExempted` declaration with a demo video, and the battery-optimization exemption justification.
- **Apple:** `NSAlarmKitUsageDescription` (set by the plugin), App Group capability on the app + widget, and the privacy manifest (UserDefaults `CA92.1` + `1C8F.1`, set in app.config.ts).
- **Blocked Android permissions** (`tools:node="remove"`): microphone, storage/media, location, camera, contacts, phone state, overlay, usage stats, DND policy access, media-playback/microphone FGS types.

## 7. In-app help text ("Why we check")

> **Why we check your settings.** Phones can block alarms in ways apps can't override. Dimebell checks your alarm permission, notifications and, on Android, your alarm volume and battery settings when you set an alarm and each time you open the app. An alarm counts only if a check passed in the 36 hours before it rings. If the last check failed, or none ran in that time, your alarm still rings, but it won't count: no charges, no rewards.
>
> **iPhone:** Alarms ring through Silent mode and Focus. iOS doesn't let apps read or change alarm volume, so keep Ringtone and Alerts volume up and run a test ring.
>
> **Android:** Some phone makers close apps to save battery. Set Dimebell's battery use to "Unrestricted" so your alarm can ring. Dimebell raises your alarm volume to your chosen minimum while it rings.
>
> **We never charge when we're unsure.** If your phone was off, the app was closed by the system, or we couldn't confirm the alarm rang, there's no charge.

## Bedtime check: how it actually works (DQ-27)
Neither iOS nor Android lets an app run a reliable background job at an exact time. So the bedtime check is a reminder notification at your bedtime. The readiness check runs every time the app opens (a cold launch, e.g. from the reminder after the app was closed overnight, or a return to the foreground) and when you set, change or turn on an alarm. A check that runs in the hour before bedtime (or later, before the alarm) is recorded as that night's bedtime check; the window only labels it. If no readiness check has run in the 36 hours before an alarm rings, that alarm carries no charges and no Grace.

**When you set an alarm (DQ-36):** the app records a check at once (it re-checks the test ring and carries the phone settings it last read, with the time they were read, so they never count as fresher than they are), then reads the phone settings again and records that full check.

**At ring time (DQ-36):** no check runs when the alarm rings. On iOS the app is not running when AlarmKit fires, and on both platforms the ring must not wait on a check. Each ring is judged by the most recent check before it (it must be under 36 hours old); that check is stored with the ring as its readiness snapshot.
