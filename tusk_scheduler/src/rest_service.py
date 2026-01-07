from fastapi import FastAPI
from tusk_scheduler.src.api.api import api_router
from fastapi.middleware.cors import CORSMiddleware
import logging, sys
from loguru import logger


# ---------------- Configure Logging ---------------#

# Configure logging for FastAPI
uvicorn_error = logging.getLogger("uvicorn.error")
uvicorn_error.disabled = False

# Disable logging of API paths
uvicorn_access = logging.getLogger("uvicorn.access")
uvicorn_access.disabled = True

# loggers = [logging.getLogger(name) for name in logging.root.manager.loggerDict]
# print(loggers)


# ---------------- Configure FastAPI APP ---------------#


def get_application() -> FastAPI:
    application = FastAPI(title="Tusk-Scheduler", version="0.1.0")
    application.include_router(api_router, prefix="/api")
    return application


app = get_application()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["ROOT"])
async def root() -> dict:
    return {"Data": "Root"}
