#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="$DIR/env"
PYZ="$DIR/virtualenv.pyz"

if [[ ! -f "$PYZ" ]]; then
  echo "Не найден $PYZ" >&2
  exit 1
fi

if [[ -x "$ENV_DIR/bin/python" ]]; then
  ENV_PYTHON="$ENV_DIR/bin/python"
elif [[ -x "$ENV_DIR/Scripts/python.exe" ]]; then
  ENV_PYTHON="$ENV_DIR/Scripts/python.exe"
else
  ENV_PYTHON=""
fi

if [[ -n "$ENV_PYTHON" ]] && "$ENV_PYTHON" -m pip --version >/dev/null 2>&1; then
  echo "Виртуальное окружение уже существует и работает: $ENV_DIR"
  "$ENV_PYTHON" -m pip --version
  exit 0
fi

if [[ -d "$ENV_DIR" ]]; then
  echo "Папка env существует, но окружение не работает. Удаляю: $ENV_DIR"
  rm -rf "$ENV_DIR"
fi

python3 "$PYZ" "$ENV_DIR"
echo "Виртуальное окружение создано: $ENV_DIR"
