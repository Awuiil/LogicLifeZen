@echo off
chcp 65001 >nul
setlocal
rem Local K8s on Windows: build the image and deploy to Docker Desktop's built-in Kubernetes
rem Usage: k8s-local.bat         build + deploy (rerun after code changes)
rem        k8s-local.bat logs    follow logs
rem        k8s-local.bat down    delete the deployment and Secrets
cd /d "%~dp0"

where docker >nul 2>nul || (echo [ERROR] docker not found. Install Docker Desktop and enable Kubernetes in its settings.& goto :fail)
where kubectl >nul 2>nul || (echo [ERROR] kubectl not found. Enable Kubernetes in Docker Desktop settings.& goto :fail)

for /f "delims=" %%c in ('kubectl config current-context') do set "CTX=%%c"
echo [INFO] Current kubectl context: %CTX%
if /i not "%CTX%"=="docker-desktop" (
    echo [WARN] Current context is not docker-desktop; the cluster may not be able to use local images.
    choice /m "Continue anyway"
    if errorlevel 2 goto :fail
)

if /i "%~1"=="logs" (
    kubectl logs -f deployment/weather-agent
    exit /b 0
)
if /i "%~1"=="down" (
    kubectl delete -k k8s\overlays\local --ignore-not-found
    kubectl delete secret weather-agent-env weather-agent-qweather-key --ignore-not-found
    exit /b 0
)

if not exist ".env" (echo [ERROR] .env not found. Copy it from .env.example and fill it in first.& goto :fail)
if not exist "ed25519-private.pem" (echo [ERROR] ed25519-private.pem not found.& goto :fail)

echo [INFO] Building image weather-agent:dev ...
docker build -t weather-agent:dev . || goto :fail

echo [INFO] Creating/updating Secrets from .env and the private key ...
kubectl create secret generic weather-agent-env --from-env-file=.env --dry-run=client -o yaml | kubectl apply -f - || goto :fail
kubectl create secret generic weather-agent-qweather-key --from-file=ed25519-private.pem --dry-run=client -o yaml | kubectl apply -f - || goto :fail

echo [INFO] Deploying ...
kubectl apply -k k8s\overlays\local || goto :fail
rem The image tag does not change, so restart Pods to pick up the new image and Secrets
kubectl rollout restart deployment/weather-agent || goto :fail
kubectl rollout status deployment/weather-agent --timeout=180s || (echo [ERROR] Pods not ready. Check logs: k8s-local.bat logs& goto :fail)

echo.
echo [INFO] Deployed: http://localhost:30080
echo        Example:  http://localhost:30080/weather?location=Hangzhou
echo        API docs: http://localhost:30080/docs
exit /b 0

:fail
echo.
pause
exit /b 1
