<!-- =============================================================================
HYDRA-UMC-UPDATER - Installs and updates the HYDRA-UMC projects
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-UPDATER banner" width="100%">
</p>

# 📦 HYDRA-UMC-UPDATER

<p align="center">🇺🇸 <b>English</b> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 📦 Detect, Install, and Manually Update the Whole HYDRA-UMC Ecosystem

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.10%2B-blue.svg" alt="Language">
  <img src="https://img.shields.io/badge/Core-stdlib%20only-brightgreen.svg" alt="Core">
  <img src="https://img.shields.io/badge/Desktop-PySide6%20%7C%20Qt%20Quick-367BF5.svg" alt="Desktop">
  <img src="https://img.shields.io/badge/Tests-1117%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.6.4-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-established-2EA44F.svg" alt="Maturity">
</p>

---

> **Safety and security status:** this ecosystem is not a certified safety system. There is no hardware E-STOP path, no firmware-enforced limits or interlocks; motion commands have moved real machines only on a 3D printer and a pick and place machine (not on a CNC or a laser), and no stop here is a safety function; firmware images are checked with CRC-32 and an Ed25519 signature, and a release build refuses the published development keys (the URTC bootloaders behind the relay no longer take a shared key: the main board verifies an Ed25519 record against a table of public keys, and an expansion board installs an image only when the main board has confirmed that exact image to it); TLS and mutual TLS are optional and off by default; no custom board has been populated or tested yet. Read the [security baseline](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) and the [threat model](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) before relying on any statement here for the safety of a person.

---

## 📋 At a glance

| | |
|---|---|
| Version | `0.6.4` |
| Maturity | Established |
| Tests | 1117 (`python -m pytest -q tests`) |
| Stack | Python 3.10+ / PySide6 / Qt Quick (QML) / Tkinter (legacy fallback) / Git / GitHub raw content |
| Target | The PC of the person using it |
| On real hardware | Not applicable: nothing here runs on hardware |

**Jump to:** [Overview](#-overview) · [Architecture](#-architecture) · [Security & Safety](#-security--safety) · [Configuration](#-configuration) · [Quick start](#-quick-start) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting) · [Repository Structure](#-repository-structure) · [Related Projects](#-related-projects)

## 🚦 Project status

Each line is one part of this repository and the light says how far it is today. It is written from what the repository can show (tests, builds, runs), not from what is planned.

🟢 Done and verified · 🟡 Works, with known limits · 🟠 Partly done or not verified yet · 🔴 Not done or not working · ⚪ Not applicable

| Area | State | What it means here |
|---|---|---|
| Software | 🟢 | Complete for its purpose and stable; the honesty check of this README lists the known limits |
| Tests | 🟢 | 1117 automated tests, run on every change |
| Real hardware | ⚪ | Not applicable: nothing here runs on hardware |
| Security | 🟡 | Access control, input limits or signatures are implemented and tested on a computer; nobody outside the project has reviewed them |
| Deployment | 🟠 | Published as a release; installing it on a clean machine is documented but not recorded |
| Documentation | 🟢 | README in eight languages, checked against the manifest on every change |

## 🎯 Overview

HYDRA-UMC-UPDATER is a small tool - windowed GUI by default, full CLI with
`--cli` - meant to run either on the real CM5 itself or on a developer's
own Windows/Linux/macOS machine (any workspace checked out the same way)
that answers three questions for every other real project it discovers
via each sibling checkout's own `hydra-umc.project.json` manifest - the
count itself is never hardcoded here, since it grows as the ecosystem
does:

1. **What's actually installed here, and what version is it?**
2. **What's the latest version published on GitHub?**
3. **If GitHub is newer, let me choose one project or a confirmed sequential batch.**

That last point is deliberate and non-negotiable: this tool never changes a
project on its own initiative. A selected-project action always needs an
explicit confirmation. The GUI may also offer **Install all missing** or
**Update all outdated**; each is a separately confirmed, sequential batch
whose projects follow the same manifest, version and safety gates. A
robot-control cell must never auto-update overnight without a person
approving the exact action. The confirmation shows the exact projects of the batch, in the order they will run.

Not every discovered project belongs on the CM5 itself, either - a few are tools a developer runs from their own PC (firmware gets compiled/flashed FROM a workstation, not built ON the cell) or apps installed on a phone/watch. Each project's own manifest records which is which (see section 3), and the GUI's project table can filter by it - every project is shown by default, so the updater itself and the SDK are never hidden.

Illustrative example (the exact project count and every version number
below is made up for the shape of the output, not a real captured run -
the real count is whatever `registry.py` discovers today, never a fixed
number baked into this doc):

```
$ hydra-umc-updater --cli status
Workspace root: /home/pi/HYDRA-UMC
PROJECT           MATURITY     ROLE      STACK       LOCAL     GITHUB    STATE
-----------------------------------------------------------------------------
HYDRA-UMC         functional   firmware  firmware-c  0.0.7     0.0.7     up to date
HYDRA-UMC-SERVER  functional   service   node        0.0.5     0.0.9     OUTDATED
HYDRA-UMC-STUDIO  functional   client    node        0.0.8     0.1.3     OUTDATED
...
59/59 installed, 2 outdated
Run `hydra-umc-updater update <project>` to update one by hand - never automatic, see this tool's own README.

$ hydra-umc-updater --cli update HYDRA-UMC-SERVER
Updating HYDRA-UMC-SERVER into /home/pi/HYDRA-UMC ...
OK  Updated /home/pi/HYDRA-UMC/HYDRA-UMC-SERVER to v0.0.9 (commit 1a2b3c4d5e6f) after a verified build; previous installation kept at /home/pi/HYDRA-UMC/HYDRA-UMC-SERVER.backup-9f3c2d1a
```

Running `hydra-umc-updater` with no arguments (or double-clicking it)
opens the same information in a dark desktop control surface instead: a
**Local Ecosystem** panel with live discovery/install/update metrics, a
manifest-driven **Project Registry** tree, and a **Safe Update** panel for
the selected project. The layout makes the real guardrails visible:
manifest discovery, one explicit project action, manual confirmation,
optional build and an on-screen activity trail; the full log of every session
is written to `~/.hydra_umc_updater/logs/`.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_1.png" alt="HYDRA-UMC-UPDATER real desktop overview" width="100%">
</p>

## 🧩 Role in HYDRA-UMC

**HYDRA-UMC-UPDATER** finds, installs and updates the HYDRA-UMC projects on the machine it runs on, by hand and one project at a time. A new version is cloned and built in a staging folder first and only then moved into place, the previous one stays as a backup, and every attempt leaves one line of evidence. It has a command line and a desktop window that call the same core. It is written for and exercised on the CM5 pilot bench; the same update flow is meant to serve the NVIDIA Jetson Orin NX 16 GB target platform (JetPack or Debian) once that board exists, and nothing of it has run there.

## 🏛️ Architecture

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-UPDATER architecture" width="100%">
</p>

### HOW A CHECK/UPDATE ACTUALLY WORKS

- **Version source**
  convention (every explicit bump increments a version number that lives
  IN a source file - `pyproject.toml`, `Cargo.toml`, `version.go`,
  `package.json`, `version.properties`, `pubspec.yaml`, or a firmware
  `#define`, depending on the project's stack) has never created a git
  tag or a GitHub Release for that bump. So this tool reads the SAME
  file every project's own `bump_version.py`/build script already
  writes, straight off the repo's default branch via GitHub's raw
  content host - not the Releases API, which would report every project
  as having no releases at all.
- **Local detection**: for each discovered project, checks whether
  a directory with that exact name exists under the workspace root (the
  standard ecosystem layout - every project as a sibling directory,
  exactly what `build-frontend.sh`/HYDRA-UMC-SUITE's own discovery
  already assume), and if so, reads its OWN local copy of that same
  version file.
- **One parsing implementation** (`version_parse.py`) is shared between
  the local read and the GitHub fetch, so a local checkout and a GitHub
  fetch are never interpreted by two independently-drifting regexes.
- **Install/update**: `git clone` (install) builds afterward as a
  separate step. Updating an EXISTING checkout is atomic-by-verification
  instead: the candidate is cloned, fast-forward-merged (never a force-
  reset, so real local edits fail loudly instead of being discarded),
  and built/verified in a fully independent staging clone FIRST - the
  live installation is only ever touched (via two back-to-back directory
  renames, the previous install kept at `<name>.backup-xxxxxxxx`, not deleted) if
  that staging build actually succeeds. A build failure, a diverged/
  dirty checkout, a crash, or a full disk at any point before that final
  promotion leaves the previous installation completely untouched and
  still operative - see `install.py`'s own `clone_or_pull` docstring.
  The staging clone's own git remote is restored to the real GitHub
  upstream right after it is created (a plain local clone would
  otherwise point it at the old install path, silently ending all future
  updates once promoted), and the installed checkout's own real local
  data (anything git considers untracked or ignored - `data/settings.json`
  and similar, excluding regenerable build artifacts) is carried into
  the staging clone before it builds, so a project's own real operational
  state survives an update instead of being stranded in the kept
  `.backup` checkout.
  Either way this runs whichever of that project's own `build-test.sh`/
  `build-test.bat` (the non-versioning check - see section 3) it
  actually has. This tool never reimplements a project's own build
  steps.

- **Signature gate, on by default**: a candidate's `build-test` script is code the candidate brings with it, run here before anything has proven that the commit is the maintainer's. The updater first runs `git verify-commit` on the accepted candidate in the staging clone and, if the commit has no signature this machine trusts (a gpg key in the keyring, or an ssh signer in `gpg.ssh.allowedSignersFile`), stops there: nothing is built or run, and the live installation is left untouched. It needs a keyring on the machine that trusts the maintainer's key; a signed version train counts as the signature of the commits it names. Switching the gate off is explicit: `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0` or `require_signed_commits: false` in the settings.

- **A fresh `.venv` after each promotion**: when the installation being replaced had a `.venv`, the promoted checkout gets a new one (`python -m venv`, then `pip install -r requirements.txt` when the project has that file) instead of none; the old one stays inside the `.backup`. Turn it off with `HYDRA_UMC_UPDATER_RECREATE_VENV=0` or the saved setting `recreate_venv`. If it cannot be created the update is reported as failed and names the backup that still holds the old one.
- **More safety nets**: one install or update at a time per workspace (lock file); a time limit on every git command and build-test, with no prompt for credentials; an unexpected error is a failed result in the window and the evidence file, never a window stuck on "working"; the signature gate also covers a first install and can be changed in the saved settings (`require_signed_commits`; an unreadable settings file counts as on), with a red notice in the window while it is off; a local commit that makes a fast-forward impossible is named in the refusal; a fresh install whose build fails is removed again; stale staging folders are cleaned at the start of a run, and `--cli prune-backups [--keep N] [--dry-run]` removes old `<name>.backup-xxxxxxxx` folders on request only.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_2.png" alt="HYDRA-UMC-UPDATER installation or update checkpoints in progress" width="100%">
</p>

### ARCHITECTURE & DESIGN DECISIONS

- **Qt Quick GUI by default, `--cli` for headless.** `main.py` checks for
  `--cli` before importing the optional PySide6 runtime, so CLI mode works on
  a genuinely headless CM5 with no display or desktop dependency. Bare
  invocation starts the QML client where the runtime is installed; the older
  Tkinter shell remains only as a temporary compatibility fallback.
- **The windowed GUI is real, 8-language multilingual (`i18n.py`) - `--cli` deliberately isn't.** Every real widget re-labels live from a language `Combobox` (en/es/fr/it/de/zh/ja/pt, the same 8 the public dashboard and every README ship), detected from a saved preference or the OS's own locale. Project/family names and each project's own real `notes`/`tech` text stay untranslated - `registry.py` is their one source of truth, and 8 parallel copies of real engineering documentation would stop it being that. `--cli` output stays English-only on purpose: it's meant to be scripted/piped, where stable, greppable text matters more than localization.
- **`deploy` is a classification, not a restriction.** Treating every
  discovered project as "a thing that belongs on the CM5" was wrong - firmware repos
  are compiled and flashed FROM a PC (the CM5 only ever needs the
  resulting binary over CAN-OTA, never this repo's own source), and
  several tools (URTC-FLASHER, HYDRA-UMC-SUITE, HYDRA-UMC-TOOL-CLI, ...)
  are meant to run on an operator's own workstation, not inside the cell
  itself. `registry.py`'s `deploy` field ("cm5" / "user-pc" / "mobile" /
  "wearable" / "dev-server") records that, and the GUI's filter uses it as a sensible
  starting point - never a hard restriction, since this same tool is also
  meant to run on a developer's own PC where every discovered project is
  fair game to inspect.
- **No per-stack build logic in this tool.** The ecosystem spans 7 toolchains (Python, Rust, Go, Node/TS, Android/Kotlin, Flutter, ARM firmware). Reimplementing `npm install && npm run build` / `cargo build --release` / `./gradlew assembleDebug` / etc. HERE would create a second place that claims to know how to build each project, guaranteed to drift from that project's own real (and already correct) checks. `install.py` instead runs only the project's own non-versioning `build-test.sh` (`build-test.bat` on Windows), which verifies without incrementing any version; a project without one is refused with "No non-versioning build-test.sh/.bat found".
- What is **installed** is the published release (or the commit of a train), not the head of the branch shown as version. Local changes and local commits are refused first; a release is then applied with `git reset --hard`.
- **GitHub raw content, not the Releases API.** See section 2 above -
  this ecosystem's versioning convention never creates a tag/release, so
  the Releases API would be actively wrong here, not just less
  convenient.
- **A transient network failure gets a real retry; a definitive answer never does.** Every real GitHub request (`github_client.py`'s `_urlopen_with_retries`) retries up to 3 times with backoff, but only for a connection that never got a response at all (DNS/timeout/reset). A real HTTP status GitHub actually returned - 404, 500, or a 403 without `Retry-After` - is never retried: GitHub already answered, and asking again would not change it, nor save any of the rate limit.
- **A malformed remote catalog fails loudly; one malformed project doesn't.** If GitHub's repository listing itself is unreachable or unparseable, `discover_remote_projects()` raises and the desktop bridge falls back to a locally-discovered project list rather than showing a broken/empty scan. One single repository's malformed manifest, by contrast, is isolated into that scan's own `errors` list and never aborts discovery of the rest - a real fixture-server test (`tests/test_github_client.py`) proves both paths.
- **CLI actions remain explicit; GUI batches remain confirmed.** The CLI
  `install`/`update` commands take one project name. The desktop GUI can also
  run **Install all missing** or **Update all outdated**, but only after a
  separate confirmation and sequentially through the same safety gates. No
  unattended automatic update exists.
- **stdlib only.** `urllib` for the GitHub fetches (`github_client.py`),
  `subprocess` for git/build-script calls (`install.py`), nothing else -
  a tool responsible for keeping every OTHER project's dependencies sane
  staying dependency-free itself is deliberate.
- **Known simplification**: HYDRA-UMC is a real multi-component firmware
  repo (6 independently-versioned binaries - see its own
  `VERSION_CHECKLIST.txt`/`build_firmware.sh`) with no single "the"
  version number. `registry.py` tracks ONE representative component per
  repo - good enough to answer "is this repo roughly up to date", not a
  replacement for `build_firmware.sh`'s own `firmware_manifest.json` for
  a real flash.

- **Order of a batch and undoing a promotion:** a project whose manifest lists repositories in `depends_on` is installed or updated after the ones it names that are in the same batch (the SDK first, the updater last; a dependency outside the batch is ignored and a cycle cannot lose a project). After a promotion the health check can be repeated (`HYDRA_UMC_UPDATER_HEALTH_RETRIES`) and, with `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` (off by default), a check that still fails puts the previous installation back and reports the update as failed.
- **Deploying on the device after a promotion (off by default):** with `HYDRA_UMC_UPDATER_OS_DEPLOY=1` (or the saved setting `os_deploy`) the updater runs `hydra-umc-os deploy <PROJECT> --apply` of HYDRA-UMC-OS after the checkout is promoted: the installer of the project keeps the program in use, installs the promoted one, restarts the unit if it runs, polls its health route and puts the old program back if it does not come back, so the health check that follows looks at the restarted service and not at the old process. A project without an installer that follows the deployment contract is a normal update; a deployment that did not hold, failed or could not start is reported as a failed update (with `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` the previous checkout is put back as well). The updater itself still restarts nothing; it has not run against a real unit on the device.

- **Version trains (off by default):** a tested set of versions, described by one file with the version and exact commit of each repository, can be installed together with `train plan|apply|rollback`. Before anything is installed the plan checks that the file is well formed and its digest matches, that every pinned commit is part of the published history with a manifest of the listed version and digest, that minimum versions and `depends_on` are met and that nothing is a cycle or an unexpected downgrade; a bad train installs nothing. `apply` and `rollback` are dry runs without `--yes` and need the `version_trains` switch, and the state before the first change is saved for the rollback. The train file can be signed (`train sign` writes an Ed25519 signature next to it) and, while trains are on, a valid signature from the public key pinned in the configuration is required by default (switch `require_signed_trains`); without it, a wrong signature or no `cryptography` package the train is refused. Signing was tested with ephemeral keys only. Tested against temporary Git repositories, not yet against the real family. `train make --out FILE` writes a train with its digest from the release generator of the SDK (sign it afterwards with `train sign`), and `train rollback --remove-new --yes` also moves the repositories the train cloned for the first time to the updater trash inside the workspace (never deleted; refused if one has uncommitted changes or moved on). A repository that another installed repository depends on (`depends_on`) is never removed, and `train trash --list` shows the trash while `train trash --empty --yes --i-understand` deletes it for good (irreversible, only inside that trash, never by itself).

- **Checking a signed image release (reads only):** `image verify release.json IMAGE --trusted-keys FILE` checks the Ed25519 signature of the release of an operating-system image (format `hydra-image-release/1`, own domain tag) against a file of trusted public keys that can hold several keys and revoke old ones, then the name, size and SHA-256 of the image and, with `--require-tag`, that the tag is signed (`git verify-tag`) and on the same commit. Without trusted keys, a signature, or a match it refuses with a reason in the eight languages and exit code 1, and nothing is applied. Tested with ephemeral keys; not run against a real image or the device.
- **Installing a signed bundle of compiled models (off by default):** `package verify BUNDLE.zip --public-key FILE` reads and checks a bundle made by HYDRA-UMC-DETECTION-HEF (`bundle.json` with the SHA-256 of every member, `registry.json`, its Ed25519 signature and the `.hef` files), and `package install BUNDLE.zip --public-key FILE --models-registry registry.json --models-dir DIR` puts it in place, but only with the `model_bundles` switch on (`HYDRA_UMC_UPDATER_MODEL_BUNDLES=1` or the saved setting). Everything is checked before the first file is written: member names, count and size, every hash, the signature of the registry with the public key of its owner and the hash of every model against its registry entry; a model that would go to an older version, or disappear from the registry, is refused unless `--allow-downgrade` is given. The previous registry and signature are kept as `.prev`. Refusals are explained in the eight languages with exit code 1. Tested with ephemeral keys and, when the detection service is next to it, with bundles made by that service itself; not run on a node with a Hailo accelerator.

## 🖼️ Screenshots

Captured on a test bench with made-up sample data and no real installation behind them.

<p align="center">
  <img src="images/screenshots/overview.png" alt="The window" width="100%">
</p>

<p align="center"><em>The window: the projects found with their maturity, stack, local and GitHub version and state, the safe-update actions for the selected one and the activity log.</em></p>

## 🔒 Security & Safety

| Threat | Defence | Where |
|---|---|---|
| A new version that does not build leaves a half-updated project | The candidate is cloned, merged and built in a separate staging folder first; the installed folder is not touched until that succeeds, then two renames move it in and keep the old one as `<name>.backup` | `install.py` |
| An update that is really a rollback, or that discards local work | The fetched manifest is validated and a lower version is rejected; only a fast-forward merge is used, and a tracked local edit stops the update loudly | `install.py`, `project_manifest.py` |
| Running code from a commit that is not the maintainer's | By default the cloned commit must pass `git verify-commit` (or be named by a signed version train) before anything it brings is run; a missing tool, an unsigned commit or an unknown key all count as not signed | `install.py` |

**What it never does:** update by itself. Every install and update is a command someone runs, and the `GITHUB_TOKEN` it can read is optional and only needs read access.

## ⚙️ Configuration

| Variable | Default | What it sets |
|---|---|---|
| `GITHUB_TOKEN` | none | optional read-only token; without one GitHub allows 60 requests per hour |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED` | `1` | a valid signature is required on the cloned commit; `0`, `false`, `no` or `off` switches the check off |
| `HYDRA_UMC_UPDATER_RECREATE_VENV` | on | `0` makes no virtual environment after a promotion: the promoted checkout has none and the old one stays in the `.backup` |
| `HYDRA_UMC_UPDATER_TRAINS` | off | `1` turns on version trains |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_TRAINS` | on | `0` accepts a train that is not signed |
| `HYDRA_UMC_UPDATER_TRAIN_PUBKEY` | - | public key a signed train is checked against |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_PACKAGES` | on | a package needs a valid signature; only the saved setting switches it off |
| `HYDRA_UMC_UPDATER_MODEL_BUNDLES` | off | `1` allows installing signed bundles of models |
| `HYDRA_UMC_WORKSPACE` | the parent folder | workspace used when `--workspace` is not given |
| `--workspace` | the parent of this folder | folder that holds one subfolder per project |
| `HYDRA_UMC_UPDATER_HEALTH_RETRIES` | `1` | Attempts of the health check after a promotion (at most 10), with a growing wait between them (`HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY`, 2 s doubled each time, at most 30 s), to give a service time to start |
| `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY` | off | `1` puts the previous installation back when the health check still fails and reports the update as failed, keeping the promoted checkout next to it |
| `HYDRA_UMC_UPDATER_OS_DEPLOY` | off | `1` runs `hydra-umc-os deploy <PROJECT> --apply` after a promotion, so that the program on the device is the promoted one (restarted if it runs, checked, put back if it does not hold); `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND` names another command |
| `HYDRA_UMC_UPDATER_NO_CACHE` | off | `1` turns off the cache kept in the home directory next to the settings file |

## 🚀 Quick start

Requires Python 3.10 or newer.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh --cli status --offline
./run.sh --cli status --workspace ~/hydra
./run.sh --cli install HYDRA-UMC-DATALAKE
./run.sh --cli update HYDRA-UMC-DATALAKE
./run.sh --cli prune-backups --keep 2 --dry-run
```

## 🧪 Testing

1117 automated tests run with `python -m pytest -q tests`. They need no hardware and nothing outside this machine.

The CI runs `HYDRA_UMC_CI=1 python tools/ci_validate.py`, which checks the manifest, the documents, the eight READMEs and the pictures.

## 🏗️ Build & Release

```bash
chmod +x build.sh   # one-time
./build.sh          # creates .venv, pip install -e ., compile-checks everything
./run.sh                              # windowed GUI (default)
./run.sh --cli status                 # what's installed, local vs. GitHub version
./run.sh --cli status --offline       # same, skipping the GitHub check
./run.sh --cli install <PROJECT-NAME> # clone + build one project not yet installed
./run.sh --cli update  <PROJECT-NAME> # pull + rebuild one project already installed
./run.sh --cli prune-backups --keep 2  # remove old <name>.backup-xxxxxxxx folders (keeps the newest 2 of each)
```

On Windows: `build.bat`, then `run.bat` (GUI) / `run.bat --cli status` /
`run.bat --cli install <name>` / `run.bat --cli update <name>`.

The preferred GUI needs the optional Qt runtime (`pip install -e ".[gui]"`;
`build.bat`/`build.sh` already install it). `--cli` has no GUI dependency and
is the correct entry point for a headless CM5. If Qt is unavailable, the
older Tkinter shell is only a compatibility fallback.

**Troubleshooting**

- `status` shows `?` for a project's local or GitHub version: its version file exists but the `native_version` entry of that project's own `hydra-umc.project.json` no longer matches where its version really lives - fix that project's manifest.
- `status` shows `-` for GitHub with no error shown: run `status`
  (without `--offline`) - `-` only appears when the GitHub check was
  skipped entirely.
- `install`/`update` fails with "No non-versioning build-test.sh/.bat found": that project has no `build-test.sh`/`build-test.bat` yet - add the ecosystem's standard one to the project (it must verify without bumping any version).
- `git merge --ff-only failed`: the local checkout has diverged history or local commits (the message names them) - move or discard them (`git status`/`git log` in that project's own directory) before retrying `update`. Uncommitted edits to tracked files are refused up front. This tool never force-resets a checkout.

## 🩺 Troubleshooting

| You see | Because | Do |
|---|---|---|
| `unauthenticated requests are capped at 60/hour` | GitHub's limit for requests without a token was reached | Wait, use `status --offline`, or set a read-only `GITHUB_TOKEN` |
| the update stops and names changed files | A tracked file of the project was edited on this machine | Commit, stash or discard that edit yourself, then run `update` again |

## 📂 Repository Structure

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-UPDATER" width="100%">
</p>

<details>
<summary>Text version of the tree</summary>

```text
HYDRA-UMC-UPDATER/
├── src/hydra_umc_updater/     source code
│   ├── __init__.py            Package description and version
│   ├── registry.py            ProjectEntry - no static catalogue; built at discovery time from each repo's own manifest
│   ├── project_manifest.py    Reads/validates a repository-owned hydra-umc.project.json
│   ├── ecosystem_catalog.py   Parser for the public JuanenRac ecosystem discovery catalog
│   ├── version_parse.py       ONE regex-extraction implementation, local+GitHub
│   ├── detect.py              Scans a workspace root for what's installed
│   ├── github_client.py       Concurrent raw-content fetch + real retry/backoff for transient network errors
│   ├── install.py             git clone/pull + delegate to the project's own build script
│   ├── i18n.py                Real, complete GUI translations (8 languages)
│   ├── qt_gui.py              Qt Quick bridge over the real discovery/update services
│   ├── qml/Main.qml           Themed desktop shell: controls, checkpoints and About
│   ├── gui.py                 Legacy Tkinter fallback if PySide6 is unavailable
│   ├── main.py                Dispatch: GUI by default, --cli for status/install/update
│   ├── evidence.py            One line of evidence for every install or update attempt: project, before, after, commit and outcome
│   ├── updater_core.py        The names that differ between the updaters of the families (ecosystem id, manifest file, variable prefix, state folder) in one profile
│   ├── evidence_export.py     Exports the evidence of the attempts to a hash-chained outbox and, if asked, to the data lake; off by default
│   ├── deploy_plan.py         Compares the manifests of the workspace with what the device runs and lists the deployment steps in dependency order; reads only
│   ├── image_release.py       Checks release.json, its Ed25519 signature against a file of trusted public keys, the SHA-256 of the image and, if asked, the signed tag; reads only and refuses on any doubt
│   ├── model_bundle.py        Checks a signed zip of models from the detection service in full (member names and sizes, every hash, the signature of its registry by the owner's public key, each model against its entry) before writing anything, then puts it in place keeping the previous registry as .prev; a downgrade is refused unless asked for; off by default
│   ├── release_channel.py     Finds the newest published release (never a draft, a pre-release only on the testing channel) and the commit its tag points at; refuses when there is none, so the head of the branch is never installed
│   ├── package_release.py     Verifies a .tgz with its .sha256 and its Ed25519 signature by the pinned key of the releases, checks its members and installs it next to its place keeping a backup; an unsigned or wrongly signed package is refused with a reason
│   ├── assets/                The application icons (HYDRA_UMC_ICON.ico and .svg)
│   ├── i18n_pt.py             Portuguese GUI translation
│   └── settings.py            Persisted user settings (the workspace root and the other choices the GUI remembers between launches)
├── tests/                     Real tests: github_client, i18n, install, project_manifest, registry
├── docs/                      documents of the project
├── images/                    README banner and screenshots
├── tools/                     project tools and CI checks
├── .github/                   CI workflow and issue templates
├── .env.example               Environment variable template
├── build.sh / build.bat       venv + editable install + compile-check
├── run.sh / run.bat           GUI default / CLI entry point
├── run-gui.vbs                Windows graphical launcher with no console window
├── bump_version.py            explicit version bump
├── bump_manifest_version.py   Syncs hydra-umc.project.json's version to the native one (--sync)
├── CHANGELOG.md               what changed in each version
├── build-test.sh              non-mutating build check
├── hydra-umc.project.json     manifest: version, maturity, family
├── pyproject.toml             package metadata
└── test.sh                    runs the tests
```

</details>

## 🗺️ Roadmap & Known limits

**Known limits today**

- A packaged standalone GUI executable (PyInstaller, matching
  HYDRA-UMC-SUITE's own `build_exe.bat`/`.sh` convention) for a
  double-click install with no `pip`/venv step at all - today's GUI still
  needs `./build.sh` first like the CLI does.
- Optional per-project dependency preflight (report missing toolchains -
  no Rust/Go/Android SDK/Flutter installed - before an `install` fails
  partway through).
- Per-component tracking for HYDRA-UMC's own multi-binary firmware
  (see the "known simplification" in section 3), once there's a real
  need beyond the single representative component this tracks today.

## 🌍 Languages

This README and the documents of the repository exist in eight languages: English, Spanish, German, French, Italian, Japanese, Chinese and Portuguese (Portugal). They are written together and checked in the CI so that the eight files have the same sections and the same links.

## 🔗 Related Projects

This project is part of the HYDRA-UMC robotics ecosystem by the same author (JuanenRac / Electro Hobby 3D). Worth knowing about, since a request might actually be about one of these rather than this repository.

**Directly Related**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — the robot-arm motherboard design: NVIDIA Jetson Orin NX host + dual-core STM32H757 (the CM5 stays as the pilot bench), meant to orchestrate up to 8 tool arms over CAN-OTA/SPI-OTA (firmware at an early stage; no populated board yet).
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — desktop (PySide6) swarm command center for multiple servers at once, packaged as a standalone executable — another standalone Python tool meant to run alongside the cell controller, the closest sibling in role (a focused CM5-side utility, not part of the robot-control path itself).
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — depends on this project as a real library for its own GitHub ecosystem discovery when building a fresh CM5 image, rather than a second, independently-drifting implementation.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — maintenance-incident coordinator: a low-privilege edge role collects a sanitized inventory/health snapshot, a control-plane role renders it read-only and asks an AI provider to suggest a diagnosis - never applies a patch or deploys anything.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — reproducible development host (Raspberry Pi 5 / CM5) that stores the ecosystem's source and runs bounded build/test tasks under a durable queue; a dedicated dev role, explicitly not an operational CM5.

**Also Part of the Ecosystem**

*Core Hardware & Platform*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — reproducible Raspberry Pi OS product layer for the CM5: read-only agent, validated config/profiles, WiFi first-contact provisioning.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — the shared JSON-Schema contract and software job-gate boundary every bridge validates its commands against (not a certified safety function).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — declarative adapter-manifest registry and validator for external-machine connectors; extends the SDK's own contract idea to external machines without replacing the industrial-gateway projects.

*Core Backend & Clients*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — the real headless backend (REST/WebSocket) every control client actually talks to.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — web control dashboard with real-time multi-robot 3D visualization.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — native Android control app with biometric login and a paired Wear OS companion.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — iOS/iPadOS control app (SwiftUI) with real-time WebSocket sync.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — native touch UI for the onboard 7" DSI touchscreen, embedded on the CM5 itself.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — desktop graphical URDF creator/editor that pushes finished models into STUDIO's own catalog.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — desktop STL model editor, transforming/replacing/removing/adding real parts in the same model catalog HYDRA-UMC-EDITOR-URDF also edits.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — coordination boundary for AGV/AMR fleets via a VDA 5050 MQTT publisher (tested against an emulated fleet only).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — high-level CNC-cell coordinator with GRBL status/control-byte access (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — coordination boundary for legged/humanoid droids, with a Boston Dynamics Spot command sender (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — laser-cell coordinator reading 3 key/enclosure/interlock GPIO signals (tested against a fake chip only; it cannot arm or fire a laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — safe high-level board-flow coordinator for OpenPnP pick-and-place.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — safe coordination boundary for Moonraker/Klipper 3D printers, with real gated job commands.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinator with a lazily imported rclpy ROS 2 transport (not yet run against a ROS 2 installation).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — coordination boundary for camera-equipped UAVs, with a MAVLink command sender (tested against an emulator only).

*Vision AI Node (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — integration hub for the Hailo-8 vision pipeline, with a real per-stage hardware-readiness check.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — real compiled-model registry with Hailo-architecture/checksum safe-load verification.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — real GStreamer pipeline + MediaMTX config generator with a real HailoRT integration boundary.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — Position-Based Visual Servoing correction law with authorisation gated on the zone state; no camera pose estimation yet.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — v0 zone-breach, calibration-freshness and E-STOP-request logic that takes object positions from a file; no detector feeds it and no physical E-STOP is wired to it yet.

*Cognitive AI Node (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — integration hub for the Hailo-10 cognitive pipeline (LLM/VLA/voice orchestration).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — real action-token encoding/decoding and trajectory generation for a Vision-Language-Action model.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — real voice front-end (VAD + intent parser) with a bounded, confirmation-gated Watch relay.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — real rule-based task decomposition and semantic error recovery over MCU error codes.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — real stdlib-only TF-IDF document search over this ecosystem's own Markdown docs.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — local, policy-gated AI maintenance technician for the ecosystem itself - observes, diagnoses and proposes fixes; the two highest risk levels are deliberately not implemented yet.

*Orchestration & Swarm*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — integration hub with a real gRPC/Protobuf health-report contract and mission state machine.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — real priority-based job queue with deduplication, over a real HTTP API.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — real gRPC-based fleet health watchdog with retry/backoff and identity-mismatch detection.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — real RRT-based 3D path planner with real obstacle/workspace collision validation.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — real CRDT LWW-Element-Map state sync, property-tested for multi-cell convergence.

*Digital Twin & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — integration hub for the digital-twin engine, with a real version-compatibility sync contract.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — hardware-in-the-loop router with a software collision interlock between simulation and real hardware (tested without real hardware).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — real forward kinematics and joint-limit validation over a real URDF subset.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — real procedural 2D scene generator with YOLO/COCO annotation export.

*Data & Analytics*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — real sqlite3-backed time-series store with a real ingest/query HTTP API.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — real FFT + statistical baseline anomaly detector with drift monitoring.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — real OEE/availability calculation over DATALAKE history, with reproducible CSV export.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — real CAN/WebSocket ingestion pipeline into DATALAKE, with sequence deduplication.

*Industrial Gateway*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — integration hub relaying to industrial protocols, with a real command allowlist/backpressure layer.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — real OPC-UA address space, verified with a real binary-protocol client session.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — real MQTT broker with optional per-client authentication and topic ACLs.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — real MTConnect `/probe` and `/current` XML endpoints with degraded-mode output.

*Complementary Tools & Ecosystem Operations*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — Smart Summaries and Anomaly Highlighting panels over DATALAKE/ANOMALY-DETECTOR, with an honest statistical fallback.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — fleet CLI with a real, stable exit-code contract, a genuine live client of HYDRA-UMC-SERVER's own API.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — WearOS companion app with haptic alert patterns and a paired-phone voice relay (not yet run on a physical watch).

## 📚 Documentation

Where to read more:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — every `--cli` subcommand, real output captured from an installed run, and the exit-code contract.
* **[docs/QML_DESKTOP_GUI.md](docs/QML_DESKTOP_GUI.md)** — how the Qt Quick/QML desktop client is structured, and how it stays a real control surface over the same backend `--cli` uses rather than a second implementation.
* [Security baseline of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Threat model of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Changelog of this repository](CHANGELOG.md)
* [License of this repository](LICENSE.md)

## 🤝 Contributing & Community

* Before a pull request run `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (or `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): it must print `CI_VALIDATION=PASS`. Do not run `build.sh` or `build.bat` for this check; building is not a check.
* The eight READMEs are written from one source in HYDRA-UMC-DOCS; do not edit them by hand. Change the source and write them again with `tools/make_readmes.py`.
* Do not state in a README what has not run: say "simulated" or "not tried on hardware" where that is the truth.
* See [CONTRIBUTING.md](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) and [SUPPORT.md](SUPPORT.md).

## 👤 AUTHOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENSE

GPL-3.0-or-later - [LICENSE](LICENSE).
