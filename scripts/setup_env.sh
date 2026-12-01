#!/usr/bin/env bash
# Recreates the toolchain on a fresh Linux x64 box (cloud container or render node).
# Idempotent. Pinned versions live here; change them only on purpose and note it in notes.md.
set -euo pipefail
BLENDER_VERSION=5.2.5
BLENDER_SHA256=6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204
BLENDER_SKILLS_COMMIT=e21818b3bc3a27aba73f516722ddc95d82f18854
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if ! blender --version 2>/dev/null | grep -q "Blender ${BLENDER_VERSION}"; then
  mkdir -p /opt/blender && cd /opt/blender
  curl -sSL -o b.tar.xz "https://download.blender.org/release/Blender5.2/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  echo "${BLENDER_SHA256}  b.tar.xz" | sha256sum -c -
  tar -xf b.tar.xz && rm b.tar.xz
  ln -sfn "/opt/blender/blender-${BLENDER_VERSION}-linux-x64" /opt/blender/current
  ln -sf /opt/blender/current/blender /usr/local/bin/blender
fi

# Software OpenGL so EEVEE/Workbench can run without a GPU (slow; see notes.md).
if ! ldconfig -p | grep -q libEGL.so.1; then
  apt-get install -y -q libegl1 libgl1 libgl1-mesa-dri libgles2 libglx-mesa0 || { apt-get update -q; apt-get install -y -q libegl1 libgl1 libgl1-mesa-dri libgles2 libglx-mesa0; }
fi

command -v ffmpeg >/dev/null || apt-get install -y -q ffmpeg
cd "$ROOT" && [ -f package.json ] && npm ci --silent || true

# Reference-only clone of the Blender skills pack (MIT). Not auto-installed as a plugin.
if [ ! -d "$ROOT/vendor/blender-skills/.git" ]; then
  git clone -q https://github.com/el4cteo/blender-skills "$ROOT/vendor/blender-skills"
  git -C "$ROOT/vendor/blender-skills" checkout -q "$BLENDER_SKILLS_COMMIT"
fi
blender --version | head -1; ffmpeg -version | head -1; node --version
