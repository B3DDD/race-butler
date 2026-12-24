#!/usr/bin/env bash
# 本机 WSL2 最小练习环境：uv → venv(python 3.12) → sglang（Part 0.2 的默认 CUDA 13 路径）
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
uv --version
uv venv "$HOME/sglang-env" --python 3.12
source "$HOME/sglang-env/bin/activate"
uv pip install --prerelease=allow sglang
python -c "import sglang; print('sglang version:', sglang.__version__)"
echo "SETUP_OK"
