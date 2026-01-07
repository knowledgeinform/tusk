from fastapi import APIRouter, status
from pydantic import BaseModel
import asyncio, time


from loguru import logger
from typing import Union, Dict, Tuple, List, Mapping

from tusk_node.src.services.macro_service import MacroManager
from models.api_models.api_model_class import API_Response_GetStatus


router = APIRouter()

mm = MacroManager()


@router.post("/clear_error")
async def clear_error() -> str:
    err = mm.clear_error()
    return err


@router.get("/get_status")
async def get_status() -> API_Response_GetStatus:
    return mm.get_status()
