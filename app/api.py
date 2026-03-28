from fastapi import FastAPI, Request, Body
from typing import Any
import uvicorn
import time


def create_app() -> FastAPI:
    app = FastAPI(title="Echo Service")

    @app.get("/")
    async def root():
        return {"message": "Echo service is running"}

    # 🔹 Echo JSON
    @app.post("/echo/json")
    async def echo_json(payload: Any = Body(...)):
        return {
            "type": "json",
            "echo": payload
        }

    # 🔹 Echo 原始 body
    @app.post("/echo/body")
    async def echo_body(request: Request):
        body = await request.body()
        return {
            "type": "raw",
            "echo": body.decode(errors="ignore")
        }

    # 🔹 Echo headers
    @app.get("/echo/headers")
    async def echo_headers(request: Request):
        return {
            "type": "headers",
            "echo": dict(request.headers)
        }

    # 🔹 Echo query
    @app.get("/echo/query")
    async def echo_query(request: Request):
        return {
            "type": "query",
            "echo": dict(request.query_params)
        }

    # 🔹 middleware（日志）
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start

        print(f"{request.method} {request.url} - {duration:.4f}s")
        return response

    return app


def run():
    uvicorn.run("app.api:create_app", factory=True, host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    run()