#!/usr/bin/env bash
# MIT License — Copyright (c) 2026 Pau Colomé

# Descarga widoco.jar en tools/ únicamente como paquete local que incluye
# OWL2VOWL (it.gov.innovazione.owl2vowl.Owl2Vowl) y los estáticos de
# webvowl_1.1.7_patched/, sin ejecutar el generador HTML ni .htaccess de WIDOCO.

set -euo pipefail

WIDOCO_VERSION="1.4.26"
WIDOCO_ASSET="widoco-${WIDOCO_VERSION}-jar-with-dependencies_JDK-17.jar"
WIDOCO_URL="https://github.com/dgarijo/Widoco/releases/download/v${WIDOCO_VERSION}/${WIDOCO_ASSET}"

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS_DIR="${REPO_ROOT}/tools"
JAR_PATH="${TOOLS_DIR}/widoco.jar"

mkdir -p "${TOOLS_DIR}"

echo "Downloading WIDOCO v${WIDOCO_VERSION} (OWL2VOWL + WebVOWL bundle) to ${JAR_PATH}..."
curl -fsSL -L "${WIDOCO_URL}" -o "${JAR_PATH}"
echo "Installed ${JAR_PATH}"
