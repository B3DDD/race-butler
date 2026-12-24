#!/usr/bin/env bash
# 续装 sglang 到已建好的 ~/sglang-env（uv 缓存会复用已下载的包）
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
uv pip install --python "$HOME/sglang-env/bin/python" --prerelease=allow sglang
"$HOME/sglang-env/bin/python" -c "import sglang; print('sglang version:', sglang.__version__)"
echo INSTALL_OK
