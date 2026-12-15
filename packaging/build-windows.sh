#!/usr/bin/env bash
# Compatibility wrapper for Git Bash; the build itself uses native PowerShell.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File packaging/build-windows.ps1 "$@"
