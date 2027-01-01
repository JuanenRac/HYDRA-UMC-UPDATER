#!/usr/bin/env bash
# HYDRA_UMC_SCRIPT_STANDARD_HEADER_BEGIN
# *****************************************************************************
# Project   : HYDRA-UMC-UPDATER
# Script    : run.sh
# Purpose   : Runtime workflow for the project entry point.
# Author    : JuanenRac (Electro Hobby 3D)
# Email     : electrohobby3d@gmail.com
# Copyright : (C) 2026 JuanenRac
# License   : GPL-3.0-or-later - see LICENSE
# *****************************************************************************
# HYDRA_UMC_SCRIPT_STANDARD_HEADER_END
# HYDRA_UMC_SCRIPT_STANDARD_BANNER_BEGIN
printf '\n*******************************************************************************\n'
printf '%s\n' "* HYDRA-UMC-UPDATER - run.sh"
printf '%s\n' "* Mode      : RUN WORKFLOW"
printf '%s\n' "* Author    : JuanenRac (Electro Hobby 3D)"
printf '%s\n' "* Email     : electrohobby3d@gmail.com"
printf '%s\n' "* Copyright : (C) 2026 JuanenRac"
printf '%s\n' "* License   : GPL-3.0-or-later - see LICENSE"
printf '%s\n' "* ------------------------------------------------------------------------- *"
printf '%s\n' "* 1. Resolve the runtime prerequisites declared by this script."
printf '%s\n' "* 2. Start the project entry point and forward user arguments unchanged."
printf '%s\n' "* 3. Preserve its result and keep an interactive terminal open."
printf '%s\n' "*******************************************************************************"
printf '\n'
# HYDRA_UMC_SCRIPT_STANDARD_BANNER_END
# Runs HYDRA-UMC-UPDATER. Run ./build.sh first.
#
# Usage:
#   ./run.sh                             - launch the windowed GUI (default)
#   ./run.sh --cli status                - what's installed, its version, GitHub's version
#   ./run.sh --cli status --offline      - same, without the GitHub check
#   ./run.sh --cli install <project>     - clone + build one project not yet installed
#   ./run.sh --cli update  <project>     - pull + rebuild one project already installed
# --cli never needs tkinter/a display - safe on a headless CM5 with no
# python3-tk installed. See main.py's own header comment.
set -uo pipefail  # no -e: we need to reach the trap below even if the process exits non-zero
cd "$(dirname "$0")"

# Keep the window open if this was double-clicked instead of run from an
# already-open terminal - matters most for `--cli status` (real output a
# double-click would otherwise flash-close before it's readable); the
# default GUI mode already blocks on its own mainloop, so this only adds
# one harmless extra prompt there. Only prompts when stdin is actually a
# terminal (never in CI/piped/non-interactive runs).
trap '[ -t 0 ] && read -r -p "Press Enter to close..." _' EXIT

# The python of the venv is used directly (no activate script); without a venv the python on the PATH is used.
if [ -x .venv/bin/python ]; then
    VPY=".venv/bin/python"
elif [ -x .venv/Scripts/python.exe ]; then
    VPY=".venv/Scripts/python.exe"
else
    VPY="python3"
    export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
fi

"$VPY" -m hydra_umc_updater.main "$@"
exit $?
