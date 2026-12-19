# LogicLifeZen

Today's weather + dressing guide service (app name **weather-agent**): given a place name, it fetches the weather from QWeather, then an LLM (OpenAI-compatible API, e.g. DeepSeek) writes a dressing guide in Chinese.

```
GET /weather?location=Hangzhou   → { location, weather, guide }
```

## Configuration

Copy `.env.example` to `.env` and fill it in; put the QWeather private key at `ed25519-private.pem` in the repo root. Neither goes into git or the image. Do not quote values in `.env`.

## Run locally (Windows)

Double-click `start.bat` or run `uv run app`, then open http://127.0.0.1:8000/docs .

## Build the image

```bash
docker build --provenance=false --sbom=false -t <registry>/<namespace>/weather-agent:v1 .
docker push <registry>/<namespace>/weather-agent:v1
```

- `--provenance=false --sbom=false` is required when pushing to Alibaba Cloud ACR Personal Edition.
- For ARM servers add `--platform linux/arm64`; if Docker Hub is unreachable add `--build-arg PYTHON_IMAGE=docker.m.daocloud.io/library/python:3.12-slim-bookworm`.

## Deploy to Kubernetes

Make sure `kubectl config current-context` points at the target cluster, then run in a Linux shell or Git Bash:

```bash
IMAGE=<registry>/<namespace>/weather-agent:v1 REGISTRY_USER=<registry-username> ./deploy.sh
```

- The script creates Secrets from `.env` and the private key, deploys `k8s/overlays/cloud` (2 replicas, ClusterIP), and waits until ready. Rerun it after changing `.env` or the image.
- `REGISTRY_USER`: for private registries. It prompts for the password and stores it as Secret `weather-agent-registry`. Only needed once.
- Other options: `--build` builds and pushes first; `NAMESPACE=prod` sets the namespace.
- Clusters in mainland China need a Docker Hub mirror on their nodes (k3s: `/etc/rancher/k3s/registries.yaml`); otherwise system Pods cannot pull the pause image and get stuck in `ContainerCreating`.

```bash
kubectl get pods -l app.kubernetes.io/name=weather-agent
kubectl logs -f deployment/weather-agent
kubectl port-forward svc/weather-agent 8000:80     # then open http://127.0.0.1:8000/docs
```

To expose it (k3s ships with Traefik): `kubectl create ingress weather-agent --class=traefik --rule="/*=weather-agent:80"`

## Local K8s on Windows (Docker Desktop)

```bat
k8s-local.bat         :: build and deploy, open http://localhost:30080
k8s-local.bat logs    :: follow logs
k8s-local.bat down    :: delete the deployment
```
