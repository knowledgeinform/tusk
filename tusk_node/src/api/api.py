from fastapi import APIRouter
from tusk_node.src.api.endpoints import uprocess_api, tec_api, motorcontroller_api
from tusk_node.src.api.endpoints import macro_api, logger_api

api_router = APIRouter()

api_router.include_router(macro_api.router, prefix="/macro", tags=["macro"])
api_router.include_router(logger_api.router, prefix="/logger", tags=["logger"])


api_router.include_router(uprocess_api.router, prefix="/uprocess")
api_router.include_router(tec_api.router, prefix="/tec")
api_router.include_router(motorcontroller_api.router, prefix="/motorcontroller")
