#!/bin/bash
# Run from the repository root after installing the locked extra and local models.
set -euo pipefail

if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
    echo "Use a native Apple Silicon terminal with Rosetta disabled." >&2
    exit 1
fi

export DUH_PADDLE_MODELS="${DUH_PADDLE_MODELS:-$HOME/.cache/duh/paddle}"
export DUH_TEST_CJK_FONT="${DUH_TEST_CJK_FONT:-/System/Library/Fonts/PingFang.ttc}"
if [[ ! -r "$DUH_TEST_CJK_FONT" ]]; then
    echo "Set DUH_TEST_CJK_FONT to a readable Chinese TTF or TTC font." >&2
    exit 1
fi

run=(uv run --offline --locked --extra paddle)
"${run[@]}" python -c 'import platform,sys
print(platform.platform(),sys.version)
if platform.machine() != "arm64" or sys.version_info[:2] != (3,12):
    sys.exit("Expected native arm64 Python 3.12.")'
"${run[@]}" python -m duh_tools.paddle_models "$DUH_PADDLE_MODELS"
"${run[@]}" duh doctor --json
"${run[@]}" pytest -m paddle -q
