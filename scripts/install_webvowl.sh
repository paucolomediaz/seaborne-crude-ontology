#!/usr/bin/env bash
# MIT License — Copyright (c) 2026 Pau Colomé

# Downloads widoco.jar into tools/ solely for OWL2VOWL
# (it.gov.innovazione.owl2vowl.Owl2Vowl) and the static webvowl_1.1.7_patched/
# assets bundled inside it. WIDOCO's HTML/LODE/.htaccess generator is not used.

set -euo pipefail

WIDOCO_VERSION="1.4.26"
WIDOCO_ASSET="widoco-${WIDOCO_VERSION}-jar-with-dependencies_JDK-17.jar"
WIDOCO_URL="https://github.com/dgarijo/Widoco/releases/download/v${WIDOCO_VERSION}/${WIDOCO_ASSET}"

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS_DIR="${REPO_ROOT}/tools"
JAR_PATH="${TOOLS_DIR}/widoco.jar"

if [ -s "${JAR_PATH}" ]; then
  echo "WIDOCO JAR already installed at ${JAR_PATH}"
  exit 0
fi

mkdir -p "${TOOLS_DIR}"

echo "Downloading WIDOCO v${WIDOCO_VERSION} (OWL2VOWL + WebVOWL bundle) to ${JAR_PATH}..."
curl -fsSL -L "${WIDOCO_URL}" -o "${JAR_PATH}"
echo "Installed ${JAR_PATH}"
