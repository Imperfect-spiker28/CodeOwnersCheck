#!/usr/bin/env bash
echo '### CodeOwnersCheck Verification' >> "$GITHUB_STEP_SUMMARY"
pytest -q >> "$GITHUB_STEP_SUMMARY"
