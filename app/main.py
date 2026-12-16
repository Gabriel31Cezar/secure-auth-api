from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.db_migrations import init_db
from app.routers import auth, filesearch, users
from app.security import limiter

init_db()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API RESTful de Autenticação/Autorização (IAM) integrada a Motor de Indexação e Busca de Imagens EXIF/GPS.",
    version=settings.PROJECT_VERSION,
)


def rate_limit_exceeded_handler(_request: Request, exc: Exception) -> JSONResponse:
    detail = getattr(exc, "detail", "Muitas requisições.")
    return JSONResponse(
        status_code=429,
        content={"detail": f"Limite de requisições excedido: {detail}"},
    )


app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# noinspection PyTypeChecker
app.add_middleware(SlowAPIMiddleware)

# noinspection PyTypeChecker
app.add_middleware(
    CORSMiddleware,
    **{
        "allow_origins": ["*"],
        "allow_credentials": True,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    },
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(filesearch.router)


@app.get("/", tags=["Sistema"])
def read_root() -> dict[str, str]:
    return {
        "message": "Secure Auth & Image Search API Operacional",
        "version": settings.PROJECT_VERSION,
    }


@app.get("/health", tags=["Sistema"])
def health_check() -> dict[str, str]:
    return {"status": "healthy"}