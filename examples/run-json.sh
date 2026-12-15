#!/usr/bin/env bash
set -euo pipefail
echo 'Running CodeOwnersCheck checks'
pytest -q
