# AltDesk

### v1.3.2
- Prevent duplicate update shutdown callbacks.
- Declining an update now opens or retains the dashboard.
- Use event-loop shutdown rather than destroying the root during update callbacks.


Lightweight Windows account organizer and credential generator. Manual registration, local storage, no master password.

## Download

[Latest Windows release](https://github.com/ItzRealFisher/AltDesk/releases/latest) — download AltDesk.exe once the build succeeds. Windows 10/11; no Python required for the compiled release.

## Features

- Random username and strong password generation
- Embedded manual Roblox sign-in window (Microsoft Edge WebView2 Runtime required)
- Searchable account list and PC assignments
- Windows DPAPI credential encryption
- Startup update checks and checksum-verified updates with confirmation
- Local encrypted backups

## Changelog

### 1.2.0
- Added account username editing and notes with duplicate checks.
- Retained mandatory startup updates for end-to-end testing.
- Embedded signup and webhook settings remain pending.


### 1.1.2
- Check for published updates before opening the dashboard.
- Require installation when a newer release is detected; declining closes the app.
- Retry or close on download failure; allow offline startup if release check fails.
- Windows runtime verification pending.


### 1.1.1
- Reset inherited PyInstaller environment during updater restart to address missing Python DLL errors.
- Windows runtime verification pending.


### 1.1.0
- Custom username prefix and 2–6 random digits.
- Configurable password length (16–32 characters).
- Direct signup URL (browser-based manual registration).
- Configurable RoPilot executable launcher.
- Account deletion with confirmation.
- Explicit current-version message in update checker.
- Embedded registration, portable export and updater runtime verification remain pending.


### 1.0.4
- Removed mandatory master password; Windows user account protects the vault.
- Optional one-time migration from legacy encrypted vault.
- Added pywin32 dependency.
- Updated README and download instructions.

### 1.0.3
- Added GitHub Actions Windows release workflow.
- Added executable update download, digest verification and restart.

### 1.0.2
- Reworked startup authentication and added persistent error logging.

### 1.0.1
- Fixed crash when password setup failed or was cancelled.

### 1.0.0
- Initial dashboard, credential generation, encrypted storage and build script.

## Build from source

Install Python 3.12 and run build.cmd. Output: dist/AltDesk.exe.

## Security and limitations

Vault files live in %LOCALAPPDATA%/AltDesk, outside the repository. DPAPI backups are generally usable only under the original Windows user and computer. Keep the old vault.bin if migrating. Software running as your Windows user may access your credentials. No bulk signup or session cookie extraction. Windows runtime and updater have not yet been independently tested. See SECURITY.md.

### v1.3.0
- Installer logs, replacement retries and restart working directory.
- Edit PC assignment and optional numeric Roblox profile ID.
- Standalone EXE bundles Python. Embedded signup, username checks and webhook remain pending.

### v1.3.1
- Embedded manual Roblox sign-in via pywebview and WebView2 in a separate process.
- No credential injection, registration automation or cookie extraction.
- Windows runtime verification pending.

### v1.3.3
- Added individual credential copy buttons and password visibility toggle.
- Enlarged dashboard and added embedded sign-in window close confirmation and minimum size.
- Existing updater unchanged. Windows runtime verification pending.

### v1.3.4
- Persist custom prefix, digit count and password length locally.
- Remove embedded browser close confirmation.
- Manual sign-in landing page and updater unchanged.

### v1.3.5
- Separate Sign In and Sign Up buttons open official Roblox pages in the embedded browser.
- Manual form entry; no automatic filling or submission.
- Existing preferences and updater retained.
