import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from materialdb.api.core.config import get_settings
from materialdb.api.routers import material_master


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(material_master.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.app_env}

    return app


app = create_app()


def run() -> None:
    uvicorn.run("materialdb.api.main:app", host="0.0.0.0", port=8000, reload=True)
