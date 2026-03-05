#!/bin/bash
# =============================================================================
# RefAMU — Build & Push Docker Images
# =============================================================================
# Usage:
#   ./build-push.sh              # build & push with tag "latest"
#   ./build-push.sh v1.2.0       # build & push with tag "v1.2.0" + "latest"
#   ./build-push.sh v1.2.0 --no-push   # build only, no push
# =============================================================================
set -euo pipefail

VERSION="${1:-latest}"
NO_PUSH="${2:-}"

REGISTRY="liksoft"
IMAGES=(
  "refamu-api:.:Dockerfile"
  "refamu-web:./web:Dockerfile"
  "refamu-publisher:.:Dockerfile.publisher"
  "refamu-consumer:.:Dockerfile.consumer"
)

echo "============================================="
echo "  RefAMU — Building Docker images"
echo "  Version: $VERSION"
echo "============================================="
echo ""

for entry in "${IMAGES[@]}"; do
  IFS=':' read -r name context dockerfile <<< "$entry"
  full_image="${REGISTRY}/${name}"

  echo "--- Building ${full_image}:${VERSION} ---"
  docker build \
    -t "${full_image}:${VERSION}" \
    -f "${context}/${dockerfile}" \
    "${context}"

  # Also tag as latest if version is not "latest"
  if [ "$VERSION" != "latest" ]; then
    docker tag "${full_image}:${VERSION}" "${full_image}:latest"
    echo "    Tagged ${full_image}:latest"
  fi

  echo ""
done

if [ "$NO_PUSH" = "--no-push" ]; then
  echo "============================================="
  echo "  Build complete (push skipped)"
  echo "============================================="
  exit 0
fi

echo "============================================="
echo "  Pushing images to Docker Hub"
echo "============================================="
echo ""

for entry in "${IMAGES[@]}"; do
  IFS=':' read -r name _ _ <<< "$entry"
  full_image="${REGISTRY}/${name}"

  echo "--- Pushing ${full_image}:${VERSION} ---"
  docker push "${full_image}:${VERSION}"

  if [ "$VERSION" != "latest" ]; then
    docker push "${full_image}:latest"
    echo "    Pushed ${full_image}:latest"
  fi

  echo ""
done

echo "============================================="
echo "  All done!"
echo "  Images pushed:"
for entry in "${IMAGES[@]}"; do
  IFS=':' read -r name _ _ <<< "$entry"
  echo "    - ${REGISTRY}/${name}:${VERSION}"
done
echo "============================================="
