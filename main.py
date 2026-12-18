from fastapi import FastAPI, Request
from core.lifespan import lifespan
from routers import exams, documents
from core.exceptions import AppError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AI Coach Project", version="1.0", lifespan=lifespan)
app.include_router(exams.router)
app.include_router(documents.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], # 어떤 출처의 요청을 허용할 것인가?
    allow_credentials=True, # 쿠키나 인증정보를 포함한 요청을 허용할 것인가?
    allow_methods=["*"], # 어떤 메소드를 허용할 것인가? (post, get, put, patch, delete)
    allow_headers=["*"]  # 요청에서 사용할 수 있는 헤더정보
)

async def app_error_handler(request: Request, exc: AppError):
    """서비스에서 낸 예외를 HTTP 응답으로 변경"""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

@app.get("/api/health")
def health():
    return {"status": "ok"}