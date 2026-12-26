#!/usr/bin/env bash
# Deploy to Kubernetes from Linux (or Git Bash)
# Usage: IMAGE=registry.example.com/ns/weather-agent:v1 ./deploy.sh [--build]
#   --build   docker build and push to IMAGE first (otherwise the image is assumed to be in the registry, e.g. built by CI)
# Optional environment variables:
#   NAMESPACE  target namespace (default: kubectl's current namespace)
#   ENV_FILE   config file (default: .env)
#   KEY_FILE   QWeather private key (default: ed25519-private.pem)
#   PYTHON_IMAGE  runtime base image for --build (use a mirror if Docker Hub is unreachable)
#   REGISTRY_USER      private registry username; when set, creates/updates pull Secret weather-agent-registry
#   REGISTRY_PASSWORD  private registry password (prompted if unset, keeping it out of shell history)
set -euo pipefail
cd "$(dirname "$0")"

: "${IMAGE:?Set IMAGE, e.g. IMAGE=registry.example.com/ns/weather-agent:v1}"
ENV_FILE="${ENV_FILE:-.env}"
KEY_FILE="${KEY_FILE:-ed25519-private.pem}"
NS_ARGS=()
[[ -n "${NAMESPACE:-}" ]] && NS_ARGS=(-n "$NAMESPACE")

[[ -f "$ENV_FILE" ]] || { echo "[ERROR] $ENV_FILE not found" >&2; exit 1; }
[[ -f "$KEY_FILE" ]] || { echo "[ERROR] $KEY_FILE not found" >&2; exit 1; }

if [[ "${1:-}" == "--build" ]]; then
  # Skip provenance/SBOM attestations, otherwise registries like Alibaba Cloud ACR Personal reject the push
  # (unknown manifest class for application/vnd.oci.empty.v1+json)
  BUILD_ARGS=(--provenance=false --sbom=false)
  [[ -n "${PYTHON_IMAGE:-}" ]] && BUILD_ARGS+=(--build-arg "PYTHON_IMAGE=$PYTHON_IMAGE")
  docker build "${BUILD_ARGS[@]}" -t "$IMAGE" .
  docker push "$IMAGE"
fi

kubectl "${NS_ARGS[@]}" create secret generic weather-agent-env \
  --from-env-file="$ENV_FILE" --dry-run=client -o yaml | kubectl "${NS_ARGS[@]}" apply -f -
kubectl "${NS_ARGS[@]}" create secret generic weather-agent-qweather-key \
  --from-file=ed25519-private.pem="$KEY_FILE" --dry-run=client -o yaml | kubectl "${NS_ARGS[@]}" apply -f -

# Private registry pull credentials (registry host is the first segment of IMAGE)
REGISTRY_SERVER="${IMAGE%%/*}"
if [[ -n "${REGISTRY_USER:-}" ]]; then
  if [[ -z "${REGISTRY_PASSWORD:-}" ]]; then
    read -rsp "Password for $REGISTRY_USER@$REGISTRY_SERVER: " REGISTRY_PASSWORD; echo
  fi
  kubectl "${NS_ARGS[@]}" create secret docker-registry weather-agent-registry \
    --docker-server="$REGISTRY_SERVER" --docker-username="$REGISTRY_USER" \
    --docker-password="$REGISTRY_PASSWORD" --dry-run=client -o yaml | kubectl "${NS_ARGS[@]}" apply -f -
elif ! kubectl "${NS_ARGS[@]}" get secret weather-agent-registry >/dev/null 2>&1; then
  echo "[NOTE] REGISTRY_USER not set and weather-agent-registry not found in the cluster; pulling anonymously (private registries will fail with ImagePullBackOff)" >&2
fi

kubectl kustomize k8s/overlays/cloud | sed "s#REPLACE_ME_IMAGE#${IMAGE}#g" | kubectl "${NS_ARGS[@]}" apply -f -
# Restart so Pods pick up the new image and Secrets even if the tag (e.g. latest) is unchanged
kubectl "${NS_ARGS[@]}" rollout restart deployment/weather-agent
kubectl "${NS_ARGS[@]}" rollout status deployment/weather-agent --timeout=180s
