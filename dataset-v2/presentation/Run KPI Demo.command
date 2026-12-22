#!/bin/zsh
set -e
cd "${0:A:h}"
for py in ../.venv/bin/python .runtime/python3 python3.12 python3; do
  if "$py" -B -c 'import demo' 2>/dev/null; then
    exec "$py" -B demo.py --live
  fi
done
echo 'Install the Python dependencies listed in dataset-v2/README.md before running this demo.'
exit 1
