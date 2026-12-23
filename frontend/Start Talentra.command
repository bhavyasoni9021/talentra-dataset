#!/bin/zsh
set -e
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v node >/dev/null; then echo "Install Node.js 22.12 or newer to start Talentra."; exit 1; fi
if [[ ! -d node_modules ]]; then npm ci --no-audit --no-fund; fi
if curl -sf http://127.0.0.1:4173/ | grep -q 'Talentra · Recruitment analytics'; then
  open http://127.0.0.1:4173/
else
  npm start
fi
