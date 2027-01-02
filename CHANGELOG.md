# Changelog

## [Unreleased]

## [0.6.5] - Rollback command and safer installs

### Added

- `rollback <PROJECT>` puts the newest backup of a project back.
- `HYDRA_UMC_UPDATER_SIGNER_FINGERPRINTS` accepts only the listed signing keys. Off by default.
- An update does not start without free space for it (`HYDRA_UMC_UPDATER_MIN_FREE_MB`, 500 by default, 0 off).

### Changed

- `install` and `update` ask before they change anything; scripts pass `--yes`.
- Archived repositories are not offered, and the GitHub token is not repeated to where a redirect points.
- A backup is dated by when it was set aside, and `prune-backups` also removes old rolled-back versions.
- Reading a project manifest ignores a field this version does not know, with a warning; a near miss of a known field and the validator of the CI still refuse it.
- A build or an installer no longer receives `GITHUB_TOKEN`/`GH_TOKEN`.
- The documentation says that the signature check is on by default, what is installed and when `git reset --hard` is used, and lists the settings that were missing.
- The README files in the eight languages state the current number of automated tests, 991.

### Fixed

- The fallback (Tk) window names the projects whose manifest cannot be read in its activity log.
- A new `.venv` after an update also installs the project of its `pyproject.toml`, so its program is there.
- The batch confirmation runs exactly the list it showed, and the notes panel follows the selected project.
- No console window flashes for the git calls, a `Retry-After` of more than a minute is not slept on, and the manifest validator accepts the three-number version of a `package.json`.
- Local files under `dist/` are carried to the updated checkout, and a Windows junction is remade instead of copying its data.
- The time limit of a build now reaches the processes it started.
- A first installation cut before its build ended is set aside instead of being listed as up to date.
- A failed `git log` is no longer taken as "no local commits".
- With `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY` on, a new `.venv` that cannot be created puts the previous installation back.
- `status --json` lists the broken manifests, and the windows name them.
- The windows do not close in the middle of an operation, a batch names every project that failed, and the older window warns when signatures are off.
- A package with no signature is no longer reported as installed from a signed one, and a setting that cannot be saved is said.
- `run.bat` keeps the exit code of the program.
- Applying the deployment plan takes the workspace lock and stops on a checkout with changed tracked files.
- Applying a train again after a failure keeps the state of before the first try.
- A damaged line of the attempt journal no longer hides the others or breaks the next one.
- A model replaced under the same file name is kept beside the new one; a damaged compressed bundle is reported.
- A manifest signature over text that cannot be encoded is refused as malformed.
- `status` says which local manifest could not be read.
- The launchers work without a virtual environment; the long Windows locale names pick their language; PySide6 6.10 or newer is required.

## [0.6.4] - Updates keep local work and prove releases by the signed tag

### Fixed

- **`train rollback` works where only signed trains are trusted:** the state this program saved before the train is accepted without asking those commits for a signature of their own.
- **Installing a package keeps the local data and edits:** local files are carried into the new folder, an edit that would be lost stops the install before anything moves, and a failed swap puts the previous installation back.
- **The health check runs without the SDK:** the check of the declared health route, and the optional roll back, no longer depend on the `durable-journal` extra.
- **A power cut between the two renames of an update is healed without the SDK:** the next run puts the previous installation back.
- **Stashes, local branches and the local git configuration survive an update.**
- **Data saved while the new version builds is kept:** the local data is copied again just before the new version takes its place.
- **A local file is never overwritten by a new version:** when the new version brings a file that exists locally and is not tracked, the update stops and names it.
- **An update no longer goes back to older code:** a checkout that already holds the release and newer commits is left as it is.
- **A release is proven by its signed tag:** the signature of the annotated tag of the release is now verified, and it must point at the commit that is installed. The commit of a release merged on the web page of GitHub is signed by GitHub, so a machine that trusted only the maintainer refused every release. `HYDRA_UMC_UPDATER_ACCEPT_SIGNED_COMMIT=1` accepts a signed commit as well (behaviour change).

### Changed

- The SDK is pinned to its release 0.8.0.2: every reference to HYDRA-UMC-SDK in this repository names the tag v0.8.0.2.
- The copy of the document policy takes the canonical text of the SDK: a `package.json` that does not hold what is expected is refused with a message instead of raising.
- The lock of the shared tools records the current text of the shared files.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

## [0.6.3] - Strict version reading and new README pictures

### Fixed

- **The `min_common` reader only accepts ASCII digits:** the shared `common_gate.py` matched versions with `\d`, which also takes Arabic-Indic and fullwidth digits, so a `min_common` written with them was read as a version. It now uses `[0-9]` and ends with `\Z`; the same change is in every copy of the file and the digest in the tests is updated. Test in `tests/test_common_gate.py`.
- **A final line break no longer passes as part of a version, a tag, a repository name, a commit or a digest:** the exact patterns ended in `$`, which also matches just before a trailing newline, so `v1.0.0` followed by a line break was taken as a release tag and a repository name or commit with one was accepted. They now end in `\Z`. `Version.from_string` also refused nothing that `int()` takes (spaces, a sign, `1_0`, non-ASCII digits, a final line break); it now accepts only plain digits. Covered by `tests/test_strict_version_text.py`.

### Changed

- The pictures of the README are taken again from the current window with made-up data; the capture tool now writes all three of them.
- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

- **The SDK is pinned to its release 0.8.0.1:** every reference to HYDRA-UMC-SDK in this repository (dependency pins, workflow downloads and the lock file where there is one) names the tag v0.8.0.1.

### Tests

- **Tests for the gaps of the release choice and of the version reader:** `tests/test_release_channel_edges.py` and `tests/test_version_parse_edges.py` pin the exact limits (a repository name of 100 and of 101 characters, tags that are not versions, flags that are not the boolean true, a chain of two and of three tag objects, a commit that is not forty lower-case hexadecimal characters, failures while reading the list or resolving the tag) and the point where the fourth component of a version starts to count.

## [0.6.2] - A real test of the fallback window, a higher coverage floor and sturdier package installs in CI

- **The shared project tool and validator are refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The coverage floor goes from 83 to 91 %:** the tests reach 91 %.

- **The baseline job also refreshes the package lists before installing the libraries of the Qt window.**

- **The coverage job refreshes the package lists before installing the libraries of the Qt window, runs on the pinned Ubuntu 24.04 image and says the share of lines and of branches apart:** it failed with a package that was no longer on the mirror, and the branch count of the coverage figure depends on the image.

- **The Tk window of the fallback interface is tested for real:** `tests/test_gui_tk_window.py` opens the window on a virtual screen and checks the tree of rows, the counters, the state of each row, the deploy filter, the notes, the switch of all languages, the refusals of install and update, the install thread with progress, success and failure, the list that comes back from GitHub, the workspace chooser and the About window. The coverage job starts the virtual screen (`xvfb`) so these tests run there; where Tk or a screen is missing they are skipped.

## [0.6.1] - Signed update train and SDK 0.8.0.0

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **No path into a user profile in the changelog:** the notes of an earlier version quoted the workspace folder of one computer; they now say `<workspace-root>` or describe it.

- **The SDK is pinned to its release 0.8.0.0:** every reference to HYDRA-UMC-SDK in this repository (dependency and workflows) names that tag.

- **A version train can be signed with the key that signs the releases:** `train sign` and the pinned public key also take an Ed25519 PEM file, and `train pubkey --key-file PATH` prints the public key to pin. The steps to make, sign and check a release train are in `docs/CLI_REFERENCE.md`. Tests added.

- **Nothing a repository brings is run without a signature, by default:** the commit that would be built must pass `git verify-commit`, or be named by a version train whose signature was checked against the pinned key. A machine with no key configured, and an unsigned head, now get a refusal and keep the installed version. Updating from GitHub works as before once the signature is there; switching the check off is explicit (`HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0` or `require_signed_commits: false`) and the window and the command line say so.
- **The READMEs state the measured test count:** the badge, the test section and the status table said 861 tests in the eight languages; the count measured by the runners is 943.

- **More tests for the signature of the update manifest, the signed packages and the command line:** the Ed25519 code is checked against a reference implementation and refuses every malformed key, point, scalar and length; a list of trusted keys with any fault is refused whole, the validity window of a key is open at its start and closed at its end, and a half-signed manifest is never taken for a legacy one. A package is refused when its manifest lies about the version, when its folder is not an installation the updater can replace, or when it needs a crypto library that is missing; executable members stay executable, a rename that fails leaves nothing behind, and a download that is not https, too large or cut is a named failure. `install`, `update` and the train lookup are tested when GitHub is unreachable, when the project is unknown or in the wrong state, and the choice between the Qt window, the Tk fallback and the command line. The coverage floor of the simulation workflow goes from 78 to 83, below the 84 % measured on main.

## [0.6.0] - The README says that a short wait asked by GitHub is retried

- **The README says that a short wait asked by GitHub is retried:** a 403 or 429 with `Retry-After` is tried again; other HTTP answers are not.

- **A cut download and a file in another encoding are reported instead of ending the program:** a download cut in the middle is asked again and then reported (it used to end the scan of the family, the release lookup, a package download or an evidence push with an error nobody handled). A settings file, a manifest, a train or a token file saved in another encoding or damaged counts as unreadable (the security options stay on) and is left as it is; a byte-order mark added by an editor is accepted.

- **Local files with names outside ASCII are no longer left behind by an update on Windows:** the names git reports were read with the code page of the console, so a file such as `configuración.json` or one with a Japanese name was not found and the updated installation was missing it (the kept previous installation still had it). Everything git writes is now read as UTF-8, which also lets a manifest or an author name with such characters through.

- **`manifest verify` checks the Ed25519 signature of an update manifest against a list of trusted keys with rotation, and a switch can require it:** a signed manifest is always checked (bad signature, unknown, revoked, not yet valid or expired key are refused); a manifest without a signature passes as legacy while `require_asymmetric_signature` is off (the default) and is refused as a downgrade when it is on, and a damaged settings file counts as on. The keys have the states `current`, `next`, `retired` and `revoked` with a validity window, the rule is that of the SDK and the tests run its conformance vectors; the messages are in the eight languages.

## [0.5.9]

- **`image delta-apply` can refuse a release older than a minimum version (`--minimum-version`):** a signed release and its signed delta of an old version stay valid for ever, so the command can be told the oldest version it may rebuild (the version of the running image, for example); an older one is refused before the delta is read and nothing is written.

- **An update without a build goes through the signed-commit gate too:** with signatures required, `update --no-build` and `train apply --no-build` merged an unsigned commit onto the installed checkout, while the first install and the staged update refused it. The accepted commit is now verified in the installed checkout before anything moves. `tests/test_install.py` covers both the refusal and the accepted case.
- **Saving a preference no longer wipes the safety settings of a damaged settings file:** a file that cannot be read counted as "signing required", but saving the language or the work folder started from nothing, wrote a valid file and dropped the signing settings. A damaged file is now left as it is, and the file is written whole (temporary file and replace). `tests/test_settings.py` covers both.

- **`image delta-apply` rebuilds the image of the other slot from the running image and a signed delta, for the A/B flow (`src/hydra_umc_updater/image_delta.py`, setting `image_delta`, off by default):** `image delta-apply release.json DELTA_DIR --base IMAGE --out-dir DIR` checks the release as `image verify` does, checks the Ed25519 signature of the delta under its own domain tag (so a release or a profile signature never passes as a delta), requires the target of the delta to be the image of the release, requires the base to be the image the delta was made from and `delta.bin` to match its record, rebuilds the image in a staging folder with every block range checked, verifies the result against the release and only then replaces the image of the other slot in one rename. It reads the base, never switches the slot, refuses an output folder that is the base's, and any doubt leaves the other slot as it was, with the reason in the eight languages and exit code 1. Tested with synthetic images, deltas built in the format of the image builder and ephemeral keys; not run against a real image or the device.

- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **The shared tools and the CI jobs have time limits:** the project tool, the validators and the build test pass a timeout to every child process (`HYDRA_UMC_GIT_TIMEOUT_S`, 120 s by default, and `HYDRA_UMC_COMMAND_TIMEOUT_S`, 3600 s by default; a value that is not a positive number means the default), and the baseline and notify jobs of the workflows carry `timeout-minutes`, so a stuck step ends with a message instead of holding a runner.
- **More tests and a simulation bench:** 38 new tests cover the refusals of the project manifest reader, the choice of release (drafts, pre-releases, unordered or broken tags, annotated tags, failing API), the rollback of a promotion, the fresh virtual environment and every exit status of the deployment on the device. A seeded bench runs the real release resolver and the real plan applier against a simulated GitHub API and a simulated device with injected faults, checking that a draft or pre-release is never chosen on the stable channel and that a plan stops at the first failed step. A new workflow runs the bench and measures the coverage of the test suite with a floor that must not go down.
All notable changes to this project are documented here.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.5.8] - **README: the platform statement:** the description says what this project serves today (the CM5 pilot bench) and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- More tests for the GitHub lookups, the signed trains, the signed model bundles and the Qt bridge: every way a single lookup can fail (a refused connection, a timeout, a reset, an unexpected error, each error status, a 404 that falls back to the native version

- **More tests for the GitHub lookups, the signed trains, the signed model bundles and the Qt bridge:** every way a single lookup can fail (a refused connection, a timeout, a reset, an unexpected error, each error status, a 404 that falls back to the native version file and a manifest that is not valid) becomes a message and never an exception, and one broken project does not stop the scan of the others; the key files, the signature file, the switch and the pinned key of the signed trains are checked edge by edge (a folder or a binary file where a key should be, a signature of another key, one character changed, a train over the size limit, a name that could leave the folder); the signed bundle of models is refused for a damaged member, a size that is not the announced one, a link that leads out of the models folder and a disk that fails while writing, and the Qt bridge is read without a screen (the state of a row for every pairing of versions, the counters, the filter by target, the selection, the eight languages, the operation panel and the refusal to start a second action). The line coverage of the package goes from 78 % to 81 % (GitHub lookups from 78 % to 95 %, signed trains from 83 % to 97 %, model bundles from 97 % to 99 %, Qt bridge from 45 % to 67 %); the window in Tk (`gui.py`) is still not run by any test. A key pair is no longer created when the folder of the keys cannot even be looked at (a parent that is a file): it says so instead of raising, and the clean-up after a failed write no longer fails on its own.

- **`package install` puts a signed bundle of compiled models in place, behind the new `model_bundles` switch (off by default):** a `.zip` made by the detection service (`bundle.json` with the SHA-256 of every member, `registry.json`, its Ed25519 signature and the `.hef` files) is read in full before anything is written: member names, count and unpacked size, every hash, the signature of the registry with the public key of its owner (`--public-key`; nothing is accepted without one) and each model against its registry entry. A model that would go to an older version, or leave the registry, is refused unless `--allow-downgrade` is given; the previous registry and signature stay as `.prev`. `package verify BUNDLE.zip` only reads and needs no switch. The refusals are translated into the eight languages. Tested with throw-away keys, tampered, truncated and oversized bundles, and bundles made by the detection service itself when it is next to this repository.

- **Tests of the safety defaults of the settings:** `tests/test_settings_safety_defaults.py` (84 tests, with a fixed-seed random mix) checks that every risky feature is off unless the file holds a real `true`, every safety check is on unless it holds a real `false`, a damaged or wrongly typed file always takes the safe side, text settings are stripped and empty ones read as unset, and the release channel never leaves `stable` for anything but `pruebas`.
- **The documentation points at the sudoers rule of the device:** the deployment command that the updater runs through `sudo -n` has its rule in HYDRA-UMC-OS (one line per project, the exact words `deploy PROJECT --apply`, no wildcard, installed only on request); the rule was run for real with `sudo -n` as the account and as a stranger in a manual workflow of that project.
- **The signing chain is checked from end to end with throw-away keys:** `tools/signing_chain_check.py` (run by the manual workflow `signing-chain.yml`) makes keys for the run, has the image builder sign a release and a golden image, verifies and installs them and a signed model package with the updater, and refuses a changed image, a changed manifest, another or a revoked key, an unsigned or foreign-project package, an older version and a manifest for a newer bootloader or another controller. The bootloader in the last check is a model; the comparison on a real board is pending.

## [0.5.7] - status warns when a project asks for newer shared contracts than the installed ones: the mincommon of a project is compared with the installed version of HYDRA-UMC-SDK and a warning is printed on the error stream (and listed... (and 2 more changes)

- **`status` warns when a project asks for newer shared contracts than the installed ones:** the `min_common` of a project is compared with the installed version of `HYDRA-UMC-SDK` and a warning is printed on the error stream (and listed under `common_notices` in the `--json` output). It only warns: no update is held back. The switch is `min_common_check` in `~/.hydra_umc_updater_settings.json` or `HYDRA_UMC_UPDATER_MIN_COMMON` (`warn`, the default, or `off`). The reading lives in `common_gate.py`, the same file in every updater, pinned by a digest in the tests.
- **The updaters are tested against one contract of manifest fields:** the same test in every updater pins the required and optional fields and the attributes of the reader's result, and compares them with the readers of the other updaters when they sit next to this repository. The contract is written down in `docs/UPDATER_CORE.md`.
- **The manifest may carry the optional `min_common`:** the oldest version of the shared contracts a project works with is accepted and read (`ProjectManifest.min_common`); a value that is not a version is ignored and never refuses the manifest, and nothing is decided by it yet. A misspelled name of the field is still refused. The publication of the field by the projects is described in `docs/UPDATER_CORE.md` as the second phase.

## [0.5.6] - The build test of the repository compiles only on CI or when allowed: for the stacks that compile (rust, go, android, flutter, firmware-c), tools/buildtest.py prints BUILDTEST=SKIPPED with exit status 2 on a plain PC, never a... (and 5 more changes)

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

- **`install` and `update` can install a whole version train instead of the latest release of each repository (`install_from_train`, off by default):** with the switch on and `train_file` set (the family's `ecosystem-release.json`, or any train), every install or update takes the exact commit and version the train lists for that repository, checked against the published history and the manifest as the train commands do; a repository the train does not list installs nothing, and the train must carry a valid signature unless `require_signed_trains` is explicitly false (this holds even while `version_trains` is off). It never falls back to the head or to a release. The three new refusals are translated into the eight languages.

- **The profile class is one file shared by the updaters of the families:** `EcosystemProfile` lives in `updater_profile.py`, which is the same file in the HYDRA-UMC, URTC and A.R.M.O.R. updaters; `tests/test_updater_profile_copy.py` pins its digest and compares the copies next to this repository, so a copy edited in one place only fails the tests.

- **Family names live in the profile:** the GitHub client, the installer, the version trains and the settings take the user agent, the environment variables, the hidden file names, the manifest file and the repository prefix from `EcosystemProfile`, so another family adopts the core by registering its profile. Behaviour and file names of this updater are unchanged.

- **A manifest may declare the gRPC health endpoint of its service:** the `service` block accepts `grpc_port` and `grpc_service` (they go together; the port is an integer from 1 to 65535 and the service a non-empty text), as the shared manifest of the SDK has done since 0.5.0. The updater only checks them: it still probes the HTTP port, the health path and the unit. Before, a repository that declared them (the orchestrator and the job dispatcher) was refused as having an unknown field.

- **Property-based tests of the signed package of a release:** `tests/test_property_package_release.py` (seeded generated cases; it needs the `cryptography` package that the development extra already installs) checks that no package whose signature was changed in any way, that was signed for another project, version or hash, that was signed by another key, or whose hash does not match is accepted (and that a package changed by someone who also rewrites its hash fails on the signature), that no link, device, pipe, `..` path, absolute path, back-slash, drive letter or `.git` member is accepted and nothing is written, that the limits of a package are exact, that the manifest inside must say the version, that a version that is not newer is refused and a newer one keeps the previous folder as a backup that is never deleted, and that an unsigned package is installed only when the person allowed it. A local mutation run of `package_release.py` killed 128 of 166 mutants the first time; the tests it pointed to were added, and the part of the module up to the installation was measured again at 96 of 99 (the rest are equivalent changes). The method and the figures are in `docs/TESTING_STRATEGY.md`. The mutation run is not part of the CI.
## [0.5.5] - The updater installs the latest stable release and never the head of the branch, packages of a release are installed only when they carry a signature of the pinned release key, and a window of the safe-update check of operating-system images is available

- **`install` and `update` take the latest stable release, never the head of the branch:** the updater asks GitHub for the newest published release that is not a draft or a pre-release, resolves its tag to the commit it points at and installs exactly that commit through the same pin checks as a train (the manifest at that commit must name the version of the tag, anti-rollback still applies). With no network, no release or a tag that does not lead to a commit it fails with the reason and installs nothing.
- **An optional testing channel, off by default:** `release_channel` in the settings file (`"stable"` unless it says `"pruebas"`, which also accepts pre-releases); any other value or a damaged file keeps `"stable"`.
- **`package verify` and `package install` handle the signed package of a release:** `<project>-<version>.tgz` with its `.sha256` and an Ed25519 `.sig` by the pinned key of the releases over `hydra-pc-pkg/1|project|version|sha256`; an unsigned or wrongly signed package is refused with the reason in the eight languages, the members are checked (no links, no paths outside, bounded size), the previous folder is kept as a backup and a version that is not newer is refused.
- **A switch for the signature of packages, on by default:** `require_signed_packages` (the environment variable can only turn it on, a damaged settings file counts as on); off only lets a package without `.sig` through with a warning, a wrong signature is always refused.
- **`tools/package_pc_release.py` packs a tag and signs it on the side of the publisher:** the key is read from `HYDRA_RELEASE_KEY` or the owner's key folder, never printed, and nothing is signed unless its public half is the pinned one.
- The new messages (the reasons of a refused package and of a missing release) exist in the eight languages; the repository structure lists the two new modules.
- **`image verify` checks a signed release of an operating-system image before anything is done with it:** `image verify release.json IMAGE --trusted-keys FILE [--require-tag --repo DIR]` checks the Ed25519 signature of `release.json` (format `hydra-image-release/1`, with its own domain tag so that a signed profile or train can never pass) against a file of trusted PUBLIC keys that can hold several keys and revoke old ones, then the name, size and SHA-256 of the image and, if asked, that the tag is signed (`git verify-tag`) and on the same commit. It only reads, fails closed with a reason in the eight languages and exit code 1, prints the fingerprint of the key that signed, and has the settings `image_release_trusted_keys`, `image_release_require_tag` and `image_release_repo`. Tested with releases built in the tests with ephemeral keys and negative cases; not run against a real image or the device.
- **The README shows a screenshot of the window** (the projects with their versions and state, the safe-update actions and the activity log), taken with made-up projects and versions by `tools/capture_screenshots.py` without any window on the screen; the list and the captions in the eight languages are in `docs/screenshots.json`.

## [0.5.4] - A common update core with an ecosystem profile, a deployment plan read from the manifests and chained evidence that can be sent to the data lake

- **`deploy-plan` shows what the device would need to run what the workspace has:** it crosses the table of installers of HYDRA-UMC-OS, the manifest of every checkout and the manifest each installer leaves next to the installed program, and lists per project whether it must be deployed, is current, is ahead, is not installed (a first installation stays manual), is not for the CM5 or has no checkout, with the steps in `depends_on` order and the command that would run. It only reads; `--apply --yes` deploys the steps through the device deployment, only with the `os_deploy` switch on, after the signature check when signatures are required, stopping at the first step that does not hold and leaving evidence per step. Tested against a simulated workspace and device tree; not run against a real device.
- **`evidence export` hands the evidence of the attempts to the fleet (off by default):** with `evidence_export` on, the new lines of `evidence.jsonl` become sha256-chained envelopes in an outbox file, `--push` sends them to the data lake (`POST /ingest/batch`, token read from a file, plain HTTP to another machine refused unless allowed, redirects never followed), and `evidence verify` finds a changed, removed or reordered envelope. New attempts now carry their time. Tested against a local server that plays the data lake; not yet tried against a running data lake.
- **The names that differ between the updaters of the families are one profile:** `updater_core` holds the ecosystem id, the manifest file, the variable prefix and the state folder, the new modules read it, and `docs/UPDATER_CORE.md` lists what the other updaters have to move to adopt it.
- The window shows a one-line hint in the eight languages while the evidence export is on.

- **The updater can deploy on the device after a promotion** (`HYDRA_UMC_UPDATER_OS_DEPLOY=1` or the saved setting `os_deploy`; off by default): after the checkout is promoted it runs `hydra-umc-os deploy <PROJECT> --apply` of HYDRA-UMC-OS (through `sudo -n` when it is not root, or the command in `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND`). The installer of the project keeps the program in use, installs the promoted one, restarts the unit if it runs, polls its health route and puts the old program back if it does not come back; the health check of the updater that follows then looks at the restarted service and not at the old process. A project without an installer that follows the contract is a normal update; a deployment that did not hold, failed or could not start is reported as a failed update (and, with `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1`, the previous checkout is put back as well). Tested with the command replaced; run against a real unit only through HYDRA-UMC-OS, not on the CM5.

## [0.5.3] - train make fills in manifest_sha256 and depends_on from the repositories

- **`train make` fills in `manifest_sha256` and `depends_on`:** for every repository that is checked out in the workspace it reads `hydra-umc.project.json` at the listed commit and writes its sha256 and the dependencies the manifest declares (`[]` when it declares none), after the same verification `train plan` makes (the commit exists and belongs to the history of the checkout, the manifest is valid and names the listed version); the finished train must be consistent (every dependency in the train or installed, no cycle) and any failing check writes nothing. A repository that is not checked out is left without the two fields and named in a note, or refused with the new `--require-manifests`; `--no-manifest-fill` writes only name, version and commit as before. Removing repositories that have untracked files stays as strict as it was.

## [0.5.2] - Version trains can be signed with Ed25519 with a key pair made by the updater and a signature required by default while trains are on, a rollback that safely removes first installs, train make and a trash that is only emptied by hand

- **`train rollback --remove-new` also takes away the repositories the train cloned for the first time, and `train make` writes the train:** `apply` now records each repository it clones, and the rollback with `--remove-new --yes` moves those folders to a trash inside the workspace (`.hydra-umc-trains/trash`, never deleted), but only a plain checkout directly inside the workspace that is still on the commit the train installed and has no modified, staged or untracked files; one failing check stops everything before anything is restored, and a plain rollback behaves as before. `train make --out FILE` builds the train with its digest from the release generator of the SDK (or a published release file with `--from-release`) without repeating its logic, refuses to overwrite and tells how to sign. The output of `train plan --json` is documented and carries a `schema_version`. A repository that another installed repository (not removed too) depends on through `depends_on` is never removed either. `train trash --list` shows the trash and `train trash --empty --yes --i-understand` deletes it for good (irreversible, only inside the trash of the workspace, never by itself).
- **`train keygen` makes the key pair of the trains:** it writes a new Ed25519 pair, the private key (owner only, never overwritten, never printed) in your own key folder `~/.hydra-umc-keys` and the public key to pin in the configuration, so a train can be signed and verified without any outside tool. Tested with ephemeral folders.
- **Version trains can be signed, and a signature is required by default while trains are on:** `train sign FILE --key-file PATH` writes `FILE.sig`, an Ed25519 signature of the exact bytes of the train (with a domain tag), and `train plan|apply` accept the train only if that signature verifies against the public key pinned in the configuration (`train_public_key` or `HYDRA_UMC_UPDATER_TRAIN_PUBKEY`). The switch `require_signed_trains` (or `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_TRAINS`) follows `version_trains` when unset, so trains stay off and unchanged by default, and a damaged settings file counts as required. The check fails closed: no signature, a wrong or malformed one, no pinned key, an unusable key or a missing `cryptography` package refuses the train. The file is read once and the verified bytes are the ones parsed. The private key is only read from an owner-only file, never printed or stored. New optional extra `signing`. Tested with ephemeral keys; not yet tried with the real release file of the family.

## [0.5.1] - Version trains with plan, apply and rollback, a health check after a promotion that can be repeated and undone, and a batch that follows depends_on

- **Version trains:** a tested set of versions described by one file (the shape of the family's release file, with optional `digest`, `manifest_sha256`, `depends_on` and `requires_min`) can be planned, installed and rolled back with `train plan|apply|rollback`. The plan explains each step in `depends_on` order and checks, before anything is installed, that the file is well formed and its digest matches, that every pinned commit is part of the published history with a manifest of the listed version and digest, that the minimum versions and dependencies are met and that nothing is a cycle or an unexpected downgrade; a bad train installs nothing. `apply` and `rollback` are dry runs without `--yes` and need the `version_trains` switch (or `HYDRA_UMC_UPDATER_TRAINS=1`), off by default, so `install`, `update` and the window behave as before. Installing a train reuses the staged, built and promoted flow of `update` on the pinned commit, and the state before the first change is saved for the rollback. The window shows a one-line hint in the eight languages while the switch is on. Tested against temporary Git repositories, with characterization tests of the current install and update.
- **The health check after a promotion can be repeated, and the promotion can be undone:** `HYDRA_UMC_UPDATER_HEALTH_RETRIES` (at most 10 attempts, default 1 as before) with a growing wait between them (`HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY`, default 2 s, doubled each time, at most 30 s) gives a service time to start; with `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` (off by default) a check that still fails puts the previous installation back and reports the update as failed, keeping the promoted checkout next to it. Tested with a real promotion.
- **The manifest parser can be pointed at another family:** `parse_manifest(..., ecosystem_id=...)` names the ecosystem a manifest must carry (HYDRA-UMC by default), the first step to share the core with the updaters of the other families.

- **A batch follows `depends_on`:** a project whose manifest lists other repositories in `depends_on` is installed or updated after the ones it names that are part of the same batch; the SDK still goes first and the updater last, a dependency outside the batch is ignored and a cycle cannot lose a project. The confirmation list shows the same order. The manifest parser accepts the field (unique repository names, never its own).

## [0.5.0] - The Qt window tested without a screen, the docs and node roles, an optional evidence field, the mcu target and the universal README

- **The window of the Qt shell is tested without a screen:** three tests drive the bridge with the offscreen Qt platform and check that it leaves the busy state whatever the background work does (a GitHub check that fails in an unexpected way, an install that raises, an install that fails normally); they are skipped where PySide6 is not installed, and the CI now installs it for them. 3 new tests.
- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree.

- **The manifest accepts the `docs` and `node` roles and an optional `evidence` field**, as the projects of EH3D declare them; before, the dashboard of the ecosystems left those projects out because their manifests were refused.
- **The manifest of a project may say `mcu` as its deployment target**, as the contract of the SDK now allows.
- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.4.9] - The list of repositories is asked for conditionally and pinned to SDK 0.3.6

- **The list of repositories is asked for conditionally** (`EtagCache`): each page of `GET /users/<owner>/repos` is sent with `If-None-Match` and its last ETag, a `304` reuses the page from the previous run (and does not count against the rate limit of an authenticated request), a `200` replaces it. The cache is a small JSON file (`~/.hydra_umc_updater_etag_cache.json`, at most 32 URLs, written atomically; one that cannot be read is an empty cache and one that cannot be written only means the next run asks in full); `HYDRA_UMC_UPDATER_NO_CACHE=1` turns it off. The command line and both windows use it. 9 new tests with a local server that answers conditional requests as GitHub does (157 in all). Reading the token from the system keyring is not done.
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- **The window no longer fills the console with `Cannot read property ... of null` when it closes:** the windows are deleted before the object their bindings read, instead of the other way round.

- **Pinned to SDK 0.3.6** (dependency and contract checkout in CI).
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.
- The SDK is now fetched at a release tag instead of the main branch, so a change of the SDK cannot break this repository by itself.
- The window texts in Spanish, French, Italian and German have their accents back (about ninety texts, such as the update, confirmation and check labels); a test keeps the unaccented spellings out and checks that every placeholder survives.
- The confirmation of an install-all or update-all batch now lists the exact projects, numbered, in the order they will run (the SDK first, the updater last). The list is built by a tested function; the dialog itself was not run here.
- After a promotion, a project whose previous installation had a `.venv` gets a fresh one (`python -m venv`, then `pip install -r requirements.txt` when the project has that file); the old one is never carried over and stays inside the backup. `HYDRA_UMC_UPDATER_RECREATE_VENV=0` or the saved setting `recreate_venv` turns it off. A `.venv` that cannot be created is reported as a failed update that names the backup. Tested with real virtual environments.

## [0.4.8] - A failure never leaves the window stuck; one install at a time; the signature gate also covers a first install

- **No more window stuck on "working":** an exception inside an install or update (git missing from the path, a file that belongs to another user, a folder in use on Windows) used to end the worker thread without a result, so every button stayed disabled until the program was restarted and nothing was written to the evidence file. Every step now comes back as an ordinary failed result, the attempt is always recorded, background-thread exceptions are written to the log file, and the Qt Quick and Tkinter windows leave the busy state whatever happens.
- **Signature gate on a first install:** `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=1` was only checked when updating, so "Install all missing" ran the build script of about fifty repositories unverified. The cloned commit is now checked before it is moved into place or built. The requirement can also be saved (`require_signed_commits` in `~/.hydra_umc_updater_settings.json`, with an optional `allowed_signers_file` for ssh signatures); a settings file that cannot be read counts as "required"; and the window shows a red notice while no signature is being checked.
- **Folder in use:** the first rename of the promotion no longer escapes as an exception. The staging clone is removed, the installation is left exactly as it was, and the message asks to close the programs that use it. On Windows an update of the updater itself from the checkout it is running in is refused up front with an explanation.
- **One install or update at a time per workspace:** a lock file in the workspace stops two windows, a window and the command line, or this tool and another one from running the promotion renames and writing the journal at the same time.
- **Time limits, no prompts:** every git command stops after 300 s and every build-test after 1800 s, and git never stops to ask for credentials, so a renamed or private repository can no longer leave the window busy forever.
- **Windows cleanup:** git's read-only pack files are made writable before a leftover staging folder is removed, so a failed build or a refused signature no longer leaves hundreds of megabytes behind.
- **Leftovers:** hidden `.<name>.update-*` and `.<name>.clone-*` folders older than two hours are removed at the start of the next run, and the new `prune-backups [--keep N] [--dry-run]` command removes old `<name>.backup-xxxxxxxx` folders on request.
- **Carry-over of local data:** build output (`node_modules`, `.venv`, `target`, `__pycache__`...) is now skipped at any depth, also when git folds it into a parent folder; symbolic links are copied as links instead of being followed; a file that cannot be copied stops the update cleanly with its name instead of failing midway.
- **Local commits:** when the checkout holds a commit the upstream does not have (for example one left by another tool), the refusal names it instead of only saying that the fast-forward failed.
- **A fresh install whose build fails** is removed again, so the project shows as not installed instead of as installed.
- **Batches:** the SDK is installed first and this updater last, and the Browse button is disabled while an operation runs; the folder is captured when the operation starts.
- **Default workspace:** `HYDRA_UMC_WORKSPACE` and `--workspace` also work when the window opens, and a copy installed as a package no longer takes a folder inside its own environment as the workspace.
- **Other fixes:** the window lists every project by default (the updater, the SDK and the rebuilder are not "cm5" projects); a project is read from its own default branch and forks are ignored when discovering; a signature step shows in the checkpoint panel; the recovery of an interrupted promotion is reported and recorded; the output kept as evidence is bounded; the icon generator writes all seven sizes to both places the icon lives; the health-check message no longer promises a retry that never happened; the optional SDK extra is pinned to a commit; unused imports removed and `ruff` runs in CI; the durable-journal tests run in CI.
- **Documentation:** the README in the eight languages, the CLI reference and the security policy describe what the code does today (only `build-test` is run, the real backup folder name, the new command and limits, the default filter).
- The button that copies the log is a small icon (two sheets) instead of words, and turns green for a moment when it has copied.
- 140 tests (27 new): failures that stop being exceptions, the lock, the signature gate on a first install, the saved requirement and a damaged settings file, a blocked rename, local commits, an uncopyable file, nested build output, read-only git files, staging cleanup, backup pruning, batch order, the default workspace and the default branch.

## [0.4.7] - Optional signature gate; Portuguese interface; the SDK test no longer depends on the environment

- **Optional signature gate:** with `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=1` the accepted candidate is checked with `git verify-commit` in the staging clone before its `build-test` script runs. A build-test script is code the candidate brings with it, so without this nothing proved the commit was the maintainer's before it ran. An unsigned commit, or one signed by a key this machine does not trust, stops the update with nothing built or run, the staging clone removed and the live installation untouched. Off by default: it needs a keyring that trusts the maintainer's key (gpg, or an ssh `allowedSignersFile`).
- **Portuguese interface:** `i18n_pt.py` covers all 130 keys of the merged English table with the same placeholders, the language menus (Qt Quick and the Tkinter fallback) offer `Português`, and a README_por.md joins the other seven.
- **Test fixed:** `test_recover_interrupted_promotions_is_a_real_noop_without_the_sdk_installed` asserted that the SDK was not importable, so it failed whenever the SDK was on the path (a sibling checkout, a pip install, or another test running first). It now makes the SDK unimportable for the block and restores the environment afterwards. 7 new tests (113 in all): the signature requirement switch, an unsigned candidate refused before the build runs, a verified one going through, no check when not required, `git verify-commit` failing on an unsigned commit, Portuguese placeholders, and the QML menu listing every language.

## [0.4.6] - A failed write of the evidence is said

- **The evidence file:** when the line of evidence of an install or update attempt cannot be written, the log now says so (it used to return nothing without a word).

## [0.4.5] - The logo shows when the updater is opened from Electro Hobby 3D Updater

- **Real bug, reported by the user:** the window icon and the logo at the top of the window were looked for next to the project's folder, which does not exist when the updater is installed as a package (as Electro Hobby 3D Updater installs it) - so they never showed when opened from there. The icons now live inside the package (`assets/`) and are shipped with it.

## [0.4.4] - The window icon shows reliably

- **Window and taskbar icon:** the `.ico` now has seven sizes (16 to 256, made from the SVG) instead of a single large one, the window is given its icon itself, and on Windows the process gets its own identity so the taskbar shows it and not the one of Python.

## [0.4.3] - Every install or update attempt leaves evidence

- `evidence.py`: after each install or update the updater appends one line to
  `<workspace>/.hydra-umc-updater/evidence.jsonl` with the project, the installed version and
  commit before and after, whether the attempt succeeded and its message. A failed or
  interrupted attempt leaves a trace and recording can never fail an update. The existing
  staging, backup and interrupted-promotion recovery are unchanged. Five new tests.

## [0.4.2] - Separate-field version patterns may carry a build entry

- The manifest parser and the version reader accept an optional `build` regex in
  the object form of `native_version.pattern`.

## [0.4.1] - Version parsing accepts an optional fourth component

- Discovery, the GitHub client and the installer read, print and compare a
  version with an optional fourth numeric component; three-part versions behave
  as before.

## [0.4.0] - Stale project counts and an out-of-date contributor guide

- Replaced every hardcoded "44"/"55"/"56 projects" reference across
  the README (all 7 languages) and `CONTRIBUTING.md` with real,
  discovery-based prose ("every discovered project") instead of a fixed
  number - the actual count is whatever `detect.py` finds today, and
  will keep drifting out of date the same way 44 became 55 became 56 if
  a fixed number is written down again. The illustrative CLI output
  example is now explicitly labeled as illustrative and uses a count
  that matches today's real ecosystem size rather than a stale one.
- `CONTRIBUTING.md`'s own guideline 4 claimed "there is no 'update
  everything' command, and no PR should add one" - false today: the GUI's
  real, operator-confirmed **Install all missing**/**Update all
  outdated** batch actions (`qt_gui.py`'s `performBatch()`) already exist
  and call the same `install_or_update()` the CLI uses, once per project,
  only after an explicit confirmation dialog. Rewritten to describe both
  correctly: the CLI/core function stays strictly one-project-at-a-time,
  and the GUI's confirmed batch mode is the one deliberate, already-shipped
  exception, not a contradiction of the rule.

## [0.3.9] - A broken git status read as a clean checkout

`_tracked_dirty_paths()` treated a `git status` that failed to even run
(not a git repository, git missing from PATH, a permissions/IO error) exactly
like "ran fine, found nothing dirty" - the one real uncommitted edit this
check exists to catch became invisible the moment the check itself broke,
and `clone_or_pull()` would proceed as if the installed checkout were
genuinely clean. Now fails closed: a `git status` failure raises a new
`DirtyCheckError`, caught at the call site and reported as a real, honest
`InstallResult(False, ...)` - the same shared gap and fix already closed in
HYDRA-UMC-OPS-AGENT's own sibling helper. 1 new regression test.

## [0.3.8]

- **Real user request: remember the workspace root and language across
  launches.** New `settings.py` - a single shared
  `~/.hydra_umc_updater_settings.json`, superseding `i18n.py`'s own
  previous language-only file (`~/.hydra_umc_updater_lang.json`, still
  read once as a real migration source so an already-configured
  language is never silently lost). The GUI's "Browse" workspace picker
  (both the Qt Quick `setWorkspaceUrl()` and the legacy Tkinter
  `_choose_workspace()`) used to reset back to `default_workspace_root()`
  (this repo's own parent directory) on every single launch - both now
  persist the real chosen directory, and a new `resolve_workspace_root()`
  prefers it (only when it is still a real, existing directory - a
  saved path pointing at a since-deleted/renamed location is never
  silently trusted) over the old heuristic, for the two GUI launch
  paths only (`--cli` subcommands keep resolving `default_workspace_root()`
  directly, so a script's behavior never depends on a GUI preference
  saved on the same machine).
- **Real user request: the activity log gets its own frame.** Used to
  be crammed at the bottom of the "Safe Update" panel, squeezed under
  the action buttons/checkpoints/safety notice - genuinely hard to read
  a real failure's last few lines while also watching the current
  operation's own checkpoints. Now its own full-height panel to the
  right of Safe Update, with its own copy button; Project Registry (the
  one `Layout.fillWidth` panel in that row) gives up the space for it
  automatically.
- Auto-refreshing GitHub on startup was already real (`UpdaterBridge.__init__()`'s
  own `self.refresh(False)`) - confirmed while investigating the above,
  no change needed there.

17 new tests (`test_settings.py`, `test_i18n.py`, `test_main.py`).

## [0.3.7] - Real, actionable messages for GitHub's own primary rate limit

- **Real, actionable messages for GitHub's own primary rate limit** -
  found while diagnosing a live report of a consuming tool
  (HYDRA-UMC-OS-REBUILDER) whose GitHub refresh silently listed fewer
  and fewer projects on repeated clicks (42 -> 9 -> 0), staying at 0
  even after restarting the app. Root cause: `discover_remote_projects()`'s
  own repo-listing call embedded a bare `str(HTTPError)` ("HTTP Error
  403: rate limit exceeded") instead of the already-existing
  `describe_http_error()` - which already knows how to say exactly when
  the limit resets and that `GITHUB_TOKEN` raises it, but was never
  used here. New `is_primary_rate_limited()` - the real detection
  condition `describe_http_error()` already used internally, now a
  reusable public predicate a caller can use to make a real decision
  (like aborting an entire batch of per-project calls early) rather
  than just describing one already-failed request. 4 new tests.

## [0.3.6] - A real post-promotion health check, wired into every promotion that declares one

Checkpoints backed by real postconditions: finishing the 2
promotion renames is not the same as a HEALTHY promotion - the real
postcondition is that the service was actually checked, not merely
that files were moved. `install.py` now builds a real
`http://127.0.0.1:<service_port><service_health_path>` target
(`_health_check_url_for()`) whenever a project's own manifest declares
BOTH fields, passes it into the durable journal (HYDRA-UMC-SDK's new
`check_service_health()`, see that project's own 0.1.9), and only
reports the promotion a real success once that endpoint genuinely
answers 2xx - a 4xx/5xx (the freshly-promoted code IS running, but is
not well) is treated as a real failure, not waved through. A project
declaring neither field behaves exactly as before this feature existed.

If the process crashes between promoting and checking, the durable
journal already recorded the health-check target before either
happened - `recover_interrupted_promotions()` now runs that pending
check for real on the next start (never repeating the clone/build), and
still refuses to mark the promotion complete until it genuinely passes.
The acceptance test: cut the process after
promoting and before checking health, restart, and the pending check
runs for real rather than announcing success prematurely.

2 new tests (`test_install.py`): a real local HTTP server answering 200
completes the promotion end to end, and a real closed port leaves the
promotion honestly reported as failed AND still pending in the journal
(the checkout itself really was promoted - only its health is in
question).

Verified: 70/70 tests, `ci_validate.py` PASS.

## [0.3.5] - An optional durable promotion journal, wired into every real promotion

This project's own real, bounded mitigation (an in-process
self-heal for the narrow gap between clone_or_pull's own 2 promotion
renames) already named the real remaining gap: not the full
transactional journal/rollback, which needed designing once and sharing
with HYDRA-UMC-OPS-AGENT's own canary_deploy.py. HYDRA-UMC-SDK now
ships that shared journal (`promotion_journal.py`) - this wires it in.

`install.py` imports `hydra_umc_sdk.promotion_journal` inside a
try/except at module load, mirroring the SAME optional-extra shape
this project's own PySide6 GUI dependency already established (see the
new `durable-journal` entry in `pyproject.toml`'s
`[project.optional-dependencies]`): the safety-critical update core
stays usable with zero external dependencies when it isn't installed -
`clone_or_pull()`'s own existing in-process self-heal is completely
unchanged either way. When it IS installed, a `PromotionRecord` is
written to disk (atomically) before the first real rename, advanced as
each rename succeeds, and completed on success - so a promotion
interrupted by a full process crash, `kill -9`, power loss, or a reboot
(not just an in-process exception) is recoverable. New
`recover_interrupted_promotions()`, called automatically at the start
of `install_or_update()` (every real entry point - CLI, Tkinter GUI, Qt
GUI - funnels through it) - a genuine no-op when nothing was pending or
when the SDK isn't installed.

4 new tests (`test_install.py`): the real no-SDK no-op default, a full
real promotion through `clone_or_pull()` with the SDK importable
leaving nothing pending in the journal, a real crash simulation healed
by `recover_interrupted_promotions()`, and confirmation
`install_or_update()` actually calls recovery before its own work.

Verified: 68/68 tests (run against this repo's own `.venv` specifically -
a stray, unrelated venv happening to be active on the shell can shadow
this project's own package with an older installed copy, silently
hiding real new test failures/passes), ci_validate PASS 0.3.5.

## [0.3.4] - Recognize the optional `deployment_target_note` manifest field

Real regression found while regenerating JuanenRac's own dashboard:
`HYDRA-UMC-DEV-SERVER`'s manifest was being rejected outright -
`unknown field(s): deployment_target_note` - excluding it completely
from both this project's own discovery/status tooling and the public
dashboard, not just from the new deployment_target value (0.3.3 already
fixed that half).

- `src/hydra_umc_updater/project_manifest.py` - `"deployment_target_note"`
  added to `optional_fields` (a real, human-readable clarification for a
  deployment_target value whose meaning isn't self-evident from the enum
  alone - optional because most values need no such note). New test
  `test_accepts_the_optional_deployment_target_note_field`, reproducing
  the exact real failure against DEV-SERVER's own live manifest before
  confirming the fix.

## [0.3.3] - Recognize the new `dev-server` deployment_target

`HYDRA-UMC-DEV-SERVER`'s own manifest declares `deployment_target:
"dev-server"` - this project's `VALID_DEPLOYMENT_TARGETS` only allowed
`cm5`/`user-pc`/`mobile`/`wearable`, so its manifest would have been
rejected outright by `validate_project_manifests.py`/
`migrate_project_manifests.py`.

- `src/hydra_umc_updater/project_manifest.py` - `"dev-server"` added to
  `VALID_DEPLOYMENT_TARGETS`. New tests
  `test_accepts_dev_server_deployment_target` and
  `test_rejects_an_unsupported_deployment_target` (the latter didn't
  exist for any deployment_target value before).
- `src/hydra_umc_updater/gui.py` and `qt_gui.py` - `"dev-server"` added
  to both GUIs' own `DEPLOY_ORDER` (Tkinter combo box and the QML
  `deployOptions` property respectively).
- `src/hydra_umc_updater/i18n.py` - `"deploy_dev-server"` added to all 7
  language blocks (en/es/fr/it/de/zh/ja) - `test_i18n.py`'s own
  every-language-same-keys test enforces this stays complete.
- README + 6 translations - the `deploy` field's own documented value
  list now includes `dev-server`.

## [0.3.2] - Promotion could destroy its own only recovery point

Found in a review pass, shared with
HYDRA-UMC-OPS-AGENT's own `canary_deploy.py` (same real gap, same real
fix - a full transactional journal/rollback across both implementations
stays real, separate future work, not claimed as done here):

- **The previous installation's own backup used a single fixed path**
  (`<name>.backup`), `rmtree`'d and overwritten on every promotion. A
  second real update after a first one already succeeded silently
  destroyed the ONLY other recoverable copy, with no way back to
  either release. Now unique per attempt (`<name>.backup-<uuid>`),
  matching OPS-AGENT's own fix - never overwrites an earlier backup.
- **A crash or exception in the narrow gap between the two promotion
  renames used to leave NO active checkout at `path` at all** - the
  single worst outcome this function's own docstring warned about but
  never actually handled. Now a best-effort self-heal: if the second
  rename (staging clone into place) fails, immediately try to rename
  the backup back so a real installation still exists, with a result
  message that distinguishes "restored" from "restore also failed."

New `test_two_successive_updates_never_overwrite_the_earlier_backup` and
`test_promotion_self_heals_when_the_second_rename_fails` in
`tests/test_install.py` (a real, injected `Path.rename` failure on
exactly the second promotion rename, nothing else) - 61/61 tests pass.

## [0.3.1] - A real tracked-file edit could still be silently discarded

- **`clone_or_pull()`'s own docstring claimed** "a real local edit... fails
  loudly... instead of being silently discarded" - true only for the
  older `verify_build=False` in-place `git merge --ff-only` path.
  Found in a review pass, a real gap an
  earlier fix didn't close: once `verify_build=True` (the default)
  moved to building in an isolated staging clone, that claim silently
  stopped being true. `git clone --local` only ever copies the
  COMMITTED object database - a genuine uncommitted edit to an
  already-tracked file lives only in the installed checkout's own
  working tree, invisible to the fresh staging clone. Its own `git
  merge --ff-only` therefore always succeeds, the build succeeds, and
  promotion renames the dirty original aside to `.backup` - the real
  edit survived only there, while `clone_or_pull()` still reported
  `ok=True`.
- **Fixed**: new `_tracked_dirty_paths()` checks upfront, before any
  fetch/staging work, whether the installed checkout has a real
  uncommitted change to a tracked file (`git status --porcelain`'s own
  codes other than `??`/`!!`, which `_real_untracked_paths()` already
  owns) - if so, the update is refused outright with the exact file(s)
  named, before anything is touched. Applies to both `verify_build`
  values.
- New `test_update_refuses_when_a_real_tracked_file_has_an_uncommitted_edit`
  reproduces an explicit exact scenario against real temporary Git
  repositories (a bare remote, a seed clone, and an "installed"
  checkout) - confirmed failing against the pre-fix code (`ok=True`,
  edit silently lost to `.backup`), now passing. Full suite:
  `PYTHONPATH=src python -m pytest tests -q` - 59 passed (was 58).
  `tools/ci_validate.py` PASS.

## [0.3.0] - Real regressions found by independent revalidation, plus prior unreleased work

A review pass reproduced 2 real regressions in
this project's own staging-clone update path (each against a real local git
remote/checkout, no mocked git). Both fixed here, each with new
regression tests:

- `git clone --local` (used to build the staging
  clone) points the new clone's own `origin` remote at the LOCAL SOURCE
  PATH it was cloned from - never this project's real GitHub upstream.
  Left uncorrected, the checkout that staging clone becomes once
  promoted ends up with `origin` pointing at itself, so every FUTURE
  `git fetch origin` fetches nothing new - silently and permanently
  stopping that checkout from ever discovering a real update again after
  its first verified-build update. Fixed: the staging clone's `origin`
  is reset to the real upstream (`github_repo_url()`) immediately after
  it is created, before build or promotion.
- `git clone --local` only ever copies the committed
  object database - a project's own real local data living untracked
  inside its checkout (`data/settings.json`, `data/users.json`, a real
  sqlite file, generated TLS material, ...) was left behind entirely
  once the old installation was renamed aside to `.backup`, a real,
  silent data loss on every update of a project that keeps any real
  local state inside its own checkout - which describes most services
  in this ecosystem. Fixed: every real file/directory the installed
  checkout's own `git status --ignored` reports as untracked or ignored
  is now copied into the staging clone before it is built, with a
  denylist (`node_modules`, `dist`, `.venv`, `__pycache__`, ...) so a
  regenerable build artifact is never carried over.
- 2 new regression tests, both passing after the fix and confirmed to
  fail against the pre-fix code.

Also includes prior unreleased work:

- **`github_client.py` distinguishes a real GitHub rate limit from any
  other HTTP error** (new `describe_http_error()`/`_retry_after_seconds()`)
  - found on code review: every
  `HTTPError` used to become the same opaque `"HTTP {code}"`, including a
  GitHub 403/429 primary rate limit, which carries a real
  `X-RateLimit-Reset` and is genuinely transient - a real failure mode
  running status/discovery across 55+ repos without a `GITHUB_TOKEN`
  (unauthenticated calls are capped at 60/hour). The message now surfaces
  the real reset time and points at `GITHUB_TOKEN`. A separate, short-lived
  secondary rate limit (403/429 with a real `Retry-After` header) is now
  actually retried within `_urlopen_with_retries` - the hourly primary
  limit still isn't, since it can be tens of minutes away and isn't worth
  blocking a foreground run for. New regression tests for both paths.
- **Real UI sizing pass, per real user feedback**: About and Copy (Activity
  Log) are now double width; Refresh is 50% wider; the About dialog's own
  Close button is now double width and its Open on GitHub button is 25%
  wider. All widths measured from the real current implicit sizes, not
  guessed. The other, unrelated "Open on GitHub" button (opens a selected
  project's own GitHub page) is untouched.

## [0.2.9] - Updating an existing checkout is now atomic-by-verification

Found on code review:

- **The bug.** Updating an existing checkout merged the candidate
  straight into the live installation with `git merge --ff-only`, then
  left building it to a later, separate step. A build failure there left
  the NEW source merged in right next to the PREVIOUS build's artifacts
  - an inconsistent install with no rollback - and the on-disk manifest
  version never actually proved the installed executable matched it.
- **The fix.** `clone_or_pull` now clones the installed checkout into a
  fully independent staging clone, fast-forward-merges the fetched
  candidate there, and builds/verifies it - all before the live
  installation is touched at all. Only if that staging build succeeds
  does promotion happen, via two back-to-back directory renames (each
  individually atomic on the same filesystem): the previous installation
  is renamed to `<name>.backup` (kept, never deleted - an operator can
  restore it by hand if the new version misbehaves despite building
  fine) and the proven-buildable staging clone is renamed into the live
  path. A build failure, a diverged/dirty checkout, a crash, or a full
  disk at any point before that final promotion leaves the previous
  installation completely untouched and still operative. The success
  message now names the real commit SHA that was verified-built, not
  just the manifest's own version string. `verify_build=False` (used
  when the caller explicitly skips the build step) restores the exact
  previous in-place-merge behavior.
- **Real Windows finding, fixed in the implementation itself, not just
  papered over in tests:** a plain `git clone --local` hardlinks object
  files from the source repo by default - reproducible testing found
  that running a build script inside a hardlinked staging clone can
  leave those objects genuinely undeletable afterward on Windows
  (`WinError 5`, not a transient lock - retrying does not help), which
  would have silently left an orphaned staging directory behind forever
  on a failed build. The staging clone now uses `--no-hardlinks`.
- 3 new tests: a successful update (confirms promotion, the backup, and
  that the STAGING build's own artifacts - not a second build - land in
  the promoted checkout), a build failure (confirms the previous
  installation is completely untouched and still builds), and
  `verify_build=False` (confirms the old in-place-merge behavior is
  unchanged for a caller that wants it).

Verified with `pytest tests/` (56/56 PASS, the exact command this
repo's own test suite is run with).

## [0.2.8] - Real family-tree bug fix (v4 manifest-discovery era)

- **Real user feedback (same 3 fixes as HYDRA-UMC-OS-REBUILDER's own
  identical pass): the GUI window now opens maximized
  (`visibility: Window.Maximized`), the Activity Log is now real,
  selectable/copyable text (a `TextArea` in a `ScrollView`, plus a real
  "Copy" button) instead of an unselectable `ListView`, and every real
  activity line - not just the last 8 the visible strip shows - now
  also lands in a real plain-text log file
  (`~/.hydra_umc_updater/logs/gui_<timestamp>.log`), shown under the
  log panel. New `UpdaterBridge.fullActivity` (the same real data as
  `activity`, unbounded) backs the new view; `activity` itself is
  unchanged. Verified live: the file is created and receives real log
  lines (including a real 56-project GitHub scan) on a real launch.
- **New `--cli status --json`**, for scripting - the same real local+
  remote discovery `status` already does, as a real JSON object
  (`projects[]` with name/maturity/role/stack/installed/path/
  local_version/github_version/state, plus installed_count/
  outdated_count/total). Real bug fixed in the same pass: `cmd_status()`
  printed `"Workspace root: ..."` (and, with `--offline`, a second plain
  line) to stdout unconditionally, ahead of the table - with `--json`
  that broke the exact machine-readability the flag promises, since
  those lines landed before the JSON object itself. Both are now gated
  on `not args.json`. New `tests/test_main.py` (this repo's first CLI
  test file) exercises the real JSON shape against monkeypatched local/
  remote discovery. Verified live against the real ecosystem too.
- **More developed About dialog**, matching HYDRA-UMC-STUDIO's own
  `About.tsx`: the placeholder "H" letter box is now the real animated
  `VectorImage` mark (same source/renderer as the main header), the
  title is a colored HYDRA-UM-C wordmark, and Version/Author/Email/
  License are now real structured rows (email opens a `mailto:` link)
  instead of two plain copyright/license text lines. New `about_tagline`/
  `about_version_label`/`about_author_label`/`about_email_label`/
  `about_license_label` keys across all 7 languages; `about_license`'s
  value expanded from the bare string "GPL-3.0" to the full license name.
- **Fixed `--cli status`'s STACK column running into LOCAL with no space**:
  the column used a fixed 12-char width, silently fine while every real
  `stack` value stayed under it - the moment a real manifest recorded the
  14-char `python-qtquick`, it printed straight into the next column
  (`python-qtquick0.0.2`). Now sized dynamically from the real data, same
  approach already used for the PROJECT column.
- **In-window real update checkpoints**: the Qt Quick Safe Update panel now
  presents Preflight, Source refresh, Manifest validation, Build-test and
  Complete with a real progress bar. These states are emitted by the existing
  `install.py` clone/fetch/validation/build workflow; they are not a simulated
  animation. GUI-launched Git/build child output is captured as bounded
  in-window evidence and a failed command marks the actual active checkpoint
  red rather than reporting a false completion.
- **Console-free graphical launch on Windows**: added `run-gui.vbs`, which
  launches the local virtual environment's `pythonw.exe` without a Command
  Prompt. Bare `run.bat` delegates to it; `run.bat --cli ...` deliberately
  preserves the terminal and pause used for diagnostics.
- **Qt Quick About panel**: the visual client again exposes author, licence,
  running version, desktop runtime and a direct repository link.
- **State-aware action panel**: the visual client now enables Install only
  for a missing checkout, enables Update only for a strictly newer GitHub
  version, and disables both for current/ahead local installations. During an
  approved operation the selected-project controls are replaced by the real
  checkpoint panel; selecting another project after completion restores the
  normal controls without sacrificing Safety Gates or Activity Log space.
- Replaced the text-only header H badge with the existing
  `images/HYDRA_UMC_ICON.svg`, kept at the original 54 px visual size, and
  aligned About to the upper-right header edge.
- **Native application icon**: generated `images/HYDRA_UMC_ICON.ico` from
  the official SVG and assigned it through Qt to the window/taskbar. Added the
  reproducible `tools/generate_app_icon.py` generator rather than maintaining
  an independently drawn binary icon.
- **Animated in-window identity**: the Qt Quick header now uses `VectorImage`
  for the official SVG and loops its supported transform animation. The native
  taskbar/window ICO remains intentionally static, as required by that OS icon
  surface.
- **Real README evidence**: replaced the obsolete conceptual preview reference
  with operator-captured `HYDRA_UMC_UPDATER_INTERFACE_1.png` (overview) and
  `HYDRA_UMC_UPDATER_INTERFACE_2.png` (completed checkpoints) in every public
  README language.
- **Documentation image placement**: the overview capture now appears after
  the desktop-interface explanation, while the checkpoint capture appears
  directly after the documented install/update flow in every README language.
- **Operator-confirmed batch maintenance**: the visual client now offers
  Install all missing and Update all outdated. Both calculate their target set
  from the live discovered local/remote state, require a separate confirmation,
  run sequentially through the existing safe per-project path, show the
  current project in checkpoints and report failures without silently stopping
  the independent later targets.

- **Qt Quick/QML desktop migration**: the preferred window is now a real
  PySide6 QML client (`qt_gui.py` + `qml/Main.qml`), not a recoloured Tk
  layout. It presents local workspace metrics, the manifest-backed project
  registry, explicit single-project Install/Update actions, visual safety
  gates and the activity trail in one animated desktop control surface.
- **One backend, two entry points**: QML calls the existing
  `discover_workspace`, `discover_remote_projects`, `fetch_all` and
  `install_or_update` services. The headless `--cli` entry point remains
  stdlib-only; a legacy Tkinter shell remains as a temporary compatibility
  fallback if the optional `PySide6` runtime is not installed.
- Added `docs/QML_DESKTOP_GUI.md`, including the real QML/Python boundary,
  visual runtime installation, safety flow and Qt linter command.
- **Second visual pass**: replaced the remaining platform-default Qt buttons,
  combo boxes and check boxes with themed QML controls. Their backgrounds,
  borders, pressed/hover states and foreground text are now explicit, avoiding
  unreadable dark platform text over the updater's dark control surface. The
  desktop typography is larger and uses a technical system-font preference
  with platform fallback instead of the small default widget font.

- **Dark desktop updater control surface**: redesigned the real Tkinter GUI
  around the documented three-panel updater workflow, rather than adding a
  separate mock screen. The left panel exposes the selected workspace and
  live project/install/update counts; the centre remains the real
  manifest-driven family tree; the right panel keeps the selected project,
  explicit Install/Update actions, safety gates and an on-screen activity
  trail together. Existing discovery, GitHub verification, confirmation and
  build flows are unchanged.
- Added `images/HYDRA_UMC_UPDATER_INTERFACE_PREVIEW.png`, a public visual
  reference for the real interface, and linked it from every README language.

- **Runtime version-mirror regression**: `pyproject.toml` and the project
  manifest correctly declared `0.2.2`, but the runtime `__version__` mirror
  had remained at `0.2.1`. It is now synchronized, and a test reads both
  source files on every test run so a future build cannot silently reintroduce
  this mismatch.
- **Clone staging and rollback coverage**: a clone now lands in a unique
  sibling staging directory and is renamed into place only after Git succeeds.
  Failed clones leave no partial installation; a real local Git divergence
  fixture proves `pull --ff-only` preserves the operator checkout unchanged.
- **Real bug found and fixed via live GUI testing**: `gui.py::_render_rows()` builds the parent/child Treeview in a single insertion pass that requires a project's parent to already be inserted (`parent_iid = entry.parent if (entry.parent and entry.parent in inserted) else ""`), on the assumption - stated in the code's own comment - that discovery sorts each family's parent before its children. That assumption broke once `detect.py::discover_workspace()` moved to dynamic, manifest-driven discovery: it only sorts alphabetically by folder name, which is frequently NOT parent-before-children (e.g. `HYDRA-UMC-ANDROID-CONTROL` sorts before its own parent `HYDRA-UMC-SERVER`). Real impact: 4 of `HYDRA-UMC-SERVER`'s 6 real children (`ANDROID-CONTROL`, `DSI`, `EDITOR-URDF`, `IOS-CONTROL`) rendered as orphaned top-level rows instead of nested under their real parent, while only `STUDIO`/`SUITE` (whose names sort after `SERVER`) nested correctly. The already-correct online `_refresh()` worker sorts `combined` by `(family, parent-first, name)` before rendering; that same sort just wasn't applied to the offline/local-only path. Fixed by sorting inside `_render_rows()` itself (not just at one call site), so it's correct for every caller - offline refresh, a filter change, a language switch - regardless of `self.locals_`'s own order.
- **Real bug fixed in `tests/test_registry.py`**: a manifest fixture built inside a non-raw Python triple-quoted string double-escaped its embedded regex (`\\d+`, `\\.`), producing invalid JSON (`\d` is not a valid JSON escape) at runtime and making the test fail with `ManifestValidationError` instead of exercising what it was meant to test. Fixed by making the string literal raw (`r'''...'''`) so only JSON's own escaping applies.
- Verified real: `pytest tests/ -q` -> 17/17 (previously 16 passed, 1 failed). A real local-discovery harness against the actual `<workspace-root>` checkout confirmed the fix - `HYDRA-UMC-SERVER` now shows 6 real children (was 2), top-level rows dropped from 28 (broken) to the expected 16, all 47 real local manifests still accounted for, and Treeview selection still survives a real language switch.

## [0.2.6]

- **Fixed a second real ecosystem-discovery bug, found while verifying the
  0.2.5 fix above**: `service.port` was required whenever a `service`
  object was present at all, so a repo declaring only `systemd_unit` (a
  background systemd worker with no listening network port - e.g.
  HYDRA-UMC-COGNITIVE-NODE, HYDRA-UMC-VISION-NODE) still failed manifest
  validation with `service.port must be an integer between 1 and 65535`.
  `port` and `systemd_unit` are now each independently optional (at least
  one is still required), and `health_path` now gives a clear
  `service.health_path requires service.port` error instead of silently
  reading a `None` port. Verified against the live ecosystem: discovery
  went from 36/55 -> 42/55 after the 0.2.5 fix alone, and all remaining
  failures were this exact port-required bug.

## [0.2.5]

- **Fixed a real ecosystem-discovery bug**: `project_manifest.py`'s `service`
  object schema rejected the `systemd_unit` field (e.g.
  `"hydra-umc-server.service"`) that 19 repositories' own manifests already
  declared - `parse_manifest()` raised `ManifestValidationError: unknown
  field(s) in service: systemd_unit` for every one of them, so
  `discover_remote_projects()` silently dropped those 19 repositories from
  every consumer (the ecosystem dashboard showed 36/55 projects, not a
  crash - just a quietly incomplete list). `service.systemd_unit` is now a
  recognized optional field (`ProjectManifest.service_systemd_unit` /
  `ProjectEntry.service_systemd_unit`), validated as a string ending in
  `.service`, with real test coverage for the accepted, optional, and
  rejected-without-suffix cases.

## [0.2.4]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.3]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.2] - Real anti-rollback and manifest validation before an update

- **`install.py`'s `clone_or_pull()`** no longer trusts "Git can fast-forward
  it" as the definition of a safe update. Before touching the working tree it
  now: fetches the remote candidate without modifying the checkout, reads and
  validates both the installed and candidate revision's own repository-owned
  `hydra-umc.project.json` (`git show <rev>:hydra-umc.project.json`, no
  checkout mutation), and refuses the update outright if the candidate's own
  declared version is lower than what's installed - a real anti-rollback
  check, not just a fast-forward check. A cloned checkout that fails manifest
  validation is discarded the same way a failed clone already was.
- New `test_refuses_a_remote_manifest_version_lower_than_the_installed_version`
  proves a real, otherwise fast-forwardable downgrade is rejected and `HEAD`
  stays exactly where it was - the same "never silently replace a healthy
  checkout" guarantee `test_diverged_pull_fails_without_resetting_local_checkout`
  already proved for a diverged branch, now covering a second real failure
  mode.
- Fixed a real, self-inflicted accuracy bug found while reviewing this work:
  `clone_or_pull()` now runs `git fetch` + `git merge --ff-only FETCH_HEAD`
  instead of a plain `git pull --ff-only`, but its own docstring and error
  message still named the old command - both corrected to match what
  actually runs, and the one test asserting on that exact error string
  updated with them.
- `docs/CLI_REFERENCE.md` updated to describe the real manifest-based
  preflight and the new downgrade-rejection test.
- 37/37 tests passing (was 36).

## [0.2.1] - Fixed a real version-mirror drift

- **`src/hydra_umc_updater/__init__.py`**'s `__version__` had fallen one
  real build behind `pyproject.toml`/the manifest, found live: running
  `python main.py` after an earlier real version bump still showed the
  OLD version in the GUI's own title bar and About dialog. Root cause:
  `bump_manifest_version.py` (called bare, no `--sync`) only touches its
  declared `native_version.file` (`pyproject.toml`) - it doesn't know
  this repo also mirrors that version into `__init__.py`, which only
  this repo's own separate `bump_version.py` keeps in sync (called
  first, from `build.bat`/`.sh`). Fixed via the real, intended sequence
  this time (`bump_version.py` then `bump_manifest_version.py --sync`).
  The same underlying gap was found and fixed across every other
  ecosystem repo with this same pyproject.toml/__init__.py mirror
  pattern this same pass.

## [0.2.0] - Real Help > About window

- **A real native menu bar** (`gui.py`) - `Help > About` opens a real,
  read-only dialog: app name, real running version (`__version__`),
  copyright/license, a genuine clickable GitHub repository link (opened
  via the stdlib `webbrowser` module, no new dependency), and the real
  Python/Tk runtime this process is actually executing under - useful,
  honest diagnostic info for a desktop tool that runs across very
  different machines (a developer's own PC today, a CM5's own desktop
  session later). Fully translated in all 7 existing languages, relabeled
  live on a language switch like every other real widget in this window.
- Real bug found and fixed by actually running this on Windows: a
  top-level `tk.Menu` assigned as a window's own `-menu` silently gains
  an implicit tearoff entry at index 0 unless it *also* gets
  `tearoff=False` (not just its submenus) - without it,
  `menubar.entryconfig(0, ...)` targeted that phantom entry instead of
  the real "Help" cascade and failed with a real `TclError`. Verified via
  a real headless-but-live `Tk()` smoke test: the About dialog opens, and
  all 7 languages relabel the menu without error.
- 36/36 tests still passing.

## [0.1.9] - Real, optional service-liveness manifest field

- **`hydra-umc.project.json`'s own schema gains a real, optional `service`
  object** (`project_manifest.py`) - `{ "port": 1-65535, "health_path"?:
  "/some/path" }`. Absent for the common case (a library/CLI/firmware/UI
  that never runs as a network service); present only for a repo that
  actually does, so HYDRA-UMC-SERVER's ecosystem status endpoint (and any
  future dashboard) can do a real liveness probe against each declared
  sibling service instead of only reading static manifest metadata. Kept
  as a genuinely optional, explicitly-recognized field (not "anything
  goes") - an unrecognized key still fails loudly, same reasoning as the
  existing top-level unknown-field check. `registry.py`'s `ProjectEntry`/
  `entry_from_manifest()` carry the new `service_port`/
  `service_health_path` through to every existing consumer (local
  discovery, GitHub-based catalog) unchanged otherwise.
- 6 new tests in `tests/test_project_manifest.py` covering: absent by
  default, a real port+health_path pair, port-only (TCP-level check),
  an out-of-range port rejected, a health_path missing its leading `/`
  rejected, and an unknown key inside `service` rejected. Full suite:
  36/36 passing (was 30). Verified the change doesn't break real local
  discovery against the actual ecosystem checkout on this machine
  (`discover_workspace()` still lists every project cleanly).

## [0.1.8] - Real retries for transient network errors, real malformed-catalog fixtures

- **Real bounded retry with backoff for transient network failures** (`github_client.py`'s `_urlopen_with_retries`): every real GitHub request this tool makes (repository listing, manifest fetch, native-version fallback) used to treat the very first network hiccup (a dropped connection, a DNS blip, a timeout) as a permanent failure. It now retries up to 3 times with exponential backoff (0.5s, 1s) before giving up - but only for genuine transport-level failures (`URLError`/`TimeoutError`/`socket.timeout`/`OSError`), never for a definitive HTTP response GitHub already gave (a 404/403/500 is real information, not noise to retry through).
- **Real fixture-server tests for a malformed remote catalog** (`tests/test_github_client.py`, new): a real local `http.server.HTTPServer` now stands in for GitHub in tests - a malformed top-level repository-list JSON, an unexpected (non-list) response shape, and one malformed manifest mixed into an otherwise-valid catalog are each proven to fail the way the code already claimed to: a total catalog failure raises a clear `RuntimeError` (already caught gracefully by both `gui.py` and `main.py`, which fall back to a locally-discovered project list), while one bad manifest is isolated into `RemoteDiscovery.errors` without aborting discovery of the other, valid projects.
- 12 new tests (`tests/test_github_client.py`) = 30 total, including direct unit coverage of the retry/backoff logic itself (recovers after N transient failures, gives up after the real max, never retries a definitive `HTTPError`) and one real end-to-end proof against a genuinely unreachable host (`127.0.0.1:1`) that `_fetch_one` really does retry before reporting a network error.
- **A healthy local checkout is never silently replaced** - already true and already covered by `test_diverged_pull_fails_without_resetting_local_checkout` in `tests/test_install.py` (a real diverged git history, `pull --ff-only` fails loudly, HEAD and file content are proven unchanged). Re-verified as part of this pass; no code change was needed here.

## [0.1.7]

- **Real bug found and fixed via live testing**: the deploy filter's "All N projects" combobox entry showed "All 0 projects" from app startup until the user happened to switch languages. `_deploy_label("all")` embeds `len(self.locals_)`, but that count was only ever recomputed inside `_apply_language()` - called once at `__init__` time (before `self.locals_` had any real projects loaded into it) and again only on a manual language switch. Neither `_refresh()`'s offline pass nor the online GitHub-check worker (both of which really do update `self.locals_`) ever triggered a recount, so the combobox stayed stuck at the stale value from whichever `_apply_language()` call last ran. Fixed by extracting the label/value rebuild into `_refresh_deploy_filter()` and calling it from both real places `self.locals_` changes, not just from a language switch. Verified live: a real `UpdaterGUI` instantiated against the actual `<workspace-root>` checkout now shows "All 47 projects" immediately after construction (previously "All 0 projects"), and switching languages still updates the label correctly with no regression.

## [0.1.6]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.1.5]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.1.1] - Real 7-language GUI translation

- **`i18n.py`** (new) - real, complete translations (not machine-placeholder text) for the windowed GUI's own UI chrome and closed vocabulary (maturity/role/deploy labels, install-state labels), in the same 7 languages (en/es/fr/it/de/zh/ja) this ecosystem's own READMEs and the public dashboard already ship. Deliberately does NOT translate project names, family names, or `notes`/`tech` free text - that stays `registry.py`'s own single source of truth, same reasoning as the dashboard's own `TRANSLATIONS` module. `--cli` mode stays English-only on purpose (meant to be scripted/piped).
- **Real language detection**: a previously saved choice (`~/.hydra_umc_updater_lang.json`) wins, then the OS's own configured locale (`locale.getlocale()`), then English - verified for real on this machine (a real Spanish-locale Windows install correctly auto-selected `es` with nothing configured).
- **`gui.py`** - every real widget (labels, buttons, checkboxes, column headings, status/state text, message boxes) now re-labels live via a new language `Combobox` next to the deploy filter, not just at startup; the current selection persists across a switch.
- **Real bug found and fixed via this pass's own live GUI testing**: `_render_rows()`'s full `delete()` + reinsert of the Treeview silently dropped the current row selection on ANY re-render (a language switch, a plain refresh, GitHub results arriving) - the notes panel would revert to its "nothing selected" placeholder even though the same real project was still logically selected. Fixed by remembering the selected iid(s) before the rebuild and restoring them afterward (for every real `_render_rows()` caller, not just the one that first surfaced it during testing).
- **13 new tests** (`tests/test_i18n.py`) - key-parity across all 7 languages, real template substitution, real fallback behavior (unknown language/key/placeholder), and real save/load round-trips against an isolated temp config file (`monkeypatch`, not the user's own real `~/.hydra_umc_updater_lang.json`).
- **`build.sh`/`build.bat`** - `i18n.py` added to the compile-check step.

## [0.0.9] - v3: real maturity/role/family classification for all 44 projects

- **`registry.py`** - `ProjectEntry` gains 5 new fields: `tech` (the real, specific technologies a project is built on, richer than the existing `stack` icon/filter category), `notes` (an honest sentence or two on what's actually implemented vs. still aspirational, separate from `note`'s build instructions), `maturity` (`"scaffolding"` / `"functional"` / `"established"` / `"production"` - see the module's own docstring for exactly how each of the 44 projects was assigned one, read from each project's own `CHANGELOG.md`, not guessed from its name or README), `role` (`"api"` / `"ui"` / `"cli"` / `"firmware"` / `"library"` / `"service"` / `"tool"`), and `family`/`parent` (the same family grouping the JuanenRac README's own "Project Catalog" tables already use, now with an explicit machine-readable parent - e.g. all 6 Data & Analytics children point `parent="HYDRA-UMC-DATALAKE"`).
- New derived indexes: `BY_MATURITY`, `BY_ROLE`, `BY_FAMILY`, `FAMILY_PARENT` (a family's own single parent, or `None` for a family with no single shared parent - "Complementary Tools" today), `CHILDREN_OF` (the real inverse of `ProjectEntry.parent`).
- **`gui.py`** - the Treeview is now a REAL parent/child tree (Tkinter's own native nesting, not a flat list): each family's parent is a top-level row with its real children nested directly under it, matching this registry's own family/parent fields. New Maturity/Role columns, maturity-based row coloring, and the notes panel now shows `entry.notes`/`entry.tech` alongside the existing build `entry.note`.
- **`main.py`** - `status` gained new MATURITY/ROLE columns and a `--notes` flag that prints each project's real notes/tech below the table.
- **`tests/test_registry.py`** - 19 new real tests (parametrized per family) verifying the new derived indexes' own internal consistency: every `parent` reference resolves, no project is its own parent, every family has exactly zero or one real parent (never a silently-picked default), `CHILDREN_OF` is a real inverse of `parent`, and registry declaration order always puts a family's parent before its children (both `detect.py`'s `scan_workspace` and the GUI's own tree-builder depend on that order).
- **`build.sh`/`build.bat`** - now install with dev extras and run the real test suite as a required step before the import check passes; `build.sh`/`build.bat`/`run.sh`/`run.bat` no longer auto-close their window on completion.
- This same pass regenerated `JuanenRac/docs/index.html` (the public dashboard) against this registry - see that repo's own CHANGELOG for the dashboard-side v3 changes (maturity/role badges, family/parent grouping, per-project notes).

## [0.0.4]
- Windowed GUI (`gui.py`, Tkinter/ttk, stdlib only) - now the DEFAULT way
  to run this tool (bare `hydra-umc-updater` / double-click), on both
  Windows (a developer's own PC) and Linux (the real CM5's own local
  desktop/VNC session). One window: a filterable project table (Project /
  Stack / Deploy target / Local / GitHub / State), a deploy-target
  dropdown, Refresh, and Install/Update buttons for the selected project -
  calling straight into the same `detect.py`/`github_client.py`/
  `install.py` the CLI already used, so there is exactly one
  install/update implementation, not two that could drift apart.
- `--cli` flag switches to the previous headless argparse CLI
  (`status`/`install`/`update`) - follows the exact
  `if "--cli" not in sys.argv: import tkinter` pattern already established
  by `URTC-FLASHER/urtc_flasher.py`, so `--cli` mode never needs tkinter
  installed or a display present, and a genuinely headless CM5 (no
  `python3-tk`) still works via `hydra-umc-updater --cli status`.
- `registry.py`: new `ProjectEntry.deploy` field ("cm5" / "user-pc" /
  "mobile" / "wearable") - not every one of the 44 projects actually
  belongs on the compute module itself. Reclassified all 44: 31 are real
  CM5-hosted services (SERVER/STUDIO/DSI/DASHBOARD-AI plus the Vision,
  Cognitive, Orchestration, Digital-Twin, Data, and Industrial-Gateway
  families), 10 are user's-own-PC tools that never get checked out or run
  ON the CM5 (every URTC-prefixed repo including URTC's own firmware -
  compiled/flashed from a PC, the CM5 only ever needs the resulting .bin
  over CAN-OTA, not this repo's own source - plus HYDRA-UMC's own
  firmware, HYDRA-UMC-SUITE, HYDRA-UMC-EDITOR-URDF, and
  HYDRA-UMC-TOOL-CLI), 2 are mobile apps, and 1 is the wearable. The GUI's
  table defaults to filtering to "CM5" on Linux and shows everything on
  Windows/macOS - always overridable from the dropdown.

- Real GUI smoke test against the actual 44-project checkout: window
  construction, the offline local scan populating all 44 rows, and the
  deploy-target filter narrowing to the expected 31 (CM5) / 10 (user-pc)
  rows. `--cli status --offline` re-verified unaffected (still 44/44
  installed, 0 parse failures) after the dispatch change in `main.py`.

## [0.0.2]
- Initial working implementation - `registry.py` (all 44 ecosystem
  projects: repo, stack, version file, extraction pattern), a shared
  `version_parse.py` used identically for local and GitHub-fetched text,
  `detect.py` (local workspace scan), `github_client.py` (concurrent raw
  GitHub content fetch of every project's latest version), `install.py`
  (git clone/pull + delegate to the target project's own build script),
  and `main.py` (the `status`/`install`/`update` CLI).
- Copyright/license header on every source file and build/run script.
- `CHANGELOG.md` (this file), full community-health files, and README.md
  plus its 4 translations.

- Real end-to-end run against the actual 44-project ecosystem checkout:
  local detection correctly read all 44 real version files with zero
  parse failures, and the real GitHub check (raw.githubusercontent.com,
  no API token needed for public repos) correctly reported 41/44 as
  "up to date" and 3 as "ahead of GitHub" - exactly the 3 projects with
  local, not-yet-pushed changes at verification time. Not a synthetic
  test - the actual registry data, the actual local files, the actual
  public GitHub repos.
