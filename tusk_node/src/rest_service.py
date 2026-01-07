from fastapi import FastAPI
from tusk_node.src.api.api import api_router
from fastapi.middleware.cors import CORSMiddleware
import getopt
import sys, os

import logging
from loguru import logger

from tusk_node.src.test_mode_config import test_config


# ----------------- Configuring Logging ------------------------*

# # Configure logging for FastAPI
# uvicorn_error = logging.getLogger("uvicorn.error")
# uvicorn_error.disabled = False

# # Disable logging of API paths
# uvicorn_access = logging.getLogger("uvicorn.access")
# uvicorn_access.disabled = True

# loggers = [logging.getLogger(name) for name in logging.root.manager.loggerDict]
# print(loggers)


# ----------------- Configuring Logging ------------------------*

try:
    opts, args = getopt.getopt(
        args=sys.argv[1:], shortopts="tp:", longopts=["test", "port="]
    )


except getopt.GetoptError as err:
    print(err)

for opt, arg in opts:
    if opt in ("-t", "--test"):
        test_config.set_test(test=True)
    else:
        pass

# ----------------- Configuring FastAPI ------------------------*


def get_application() -> FastAPI:
    application = FastAPI(title="Tusk_Node", version="0.1.0")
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
