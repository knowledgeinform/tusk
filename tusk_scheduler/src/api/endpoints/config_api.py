from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse
from typing import List
from loguru import logger

from tusk_scheduler.src.services.tusk_service import TuskManager

tm = TuskManager()

router = APIRouter()


@router.post("/upload_system_files")
async def upload_system_files(files: List[UploadFile]):
    for file in files:
        try:
            await tm.cm.add(f=file, type="System")
            logger.opt(colors=True).success(
                f"Succesfully uploaded system config file: <w>{file.filename}.</w>"
            )
        except Exception as err:
            logger.exception(err)


@router.post("/upload_module_files")
async def upload_module_files(files: List[UploadFile]):
    for file in files:
        try:
            await tm.cm.add(f=file, type="Module")
            logger.opt(colors=True).success(
                f"Succesfully uploaded module config file: <w>{file.filename}.</w>"
            )
        except Exception as err:
            logger.exception(err)


@router.get("/cached_list")
async def cached_config_list():
    return list(tm.cm.list_cached())


@router.get("/saved_list")
async def saved_config_list():
    return tm.cm.list_saved()


@router.get("/view_file")
async def view_file(file_name: str):
    return tm.cm.get_config_obj(file_name=file_name).get_val()


@router.post("/clear_cached")
async def clear_cached():
    tm.cm.clear_cached()
    logger.success(f"Cleared all config files cached in memory.")


@router.post("/clear_saved")
async def clear_saved():
    files = tm.cm.list_saved()
    tm.cm.delete_saved()
    logger.success(f"Cleared all config files in config directory: {files}.")


@router.post("/load_saved")
async def load_saved(file_name: str):
    try:
        await tm.cm.load_saved(file_name=file_name)
        logger.success(f"Succesfully cached config {file_name} into memory.")
    except OSError as err:
        logger.error(err.__repr__())


@router.post("/load_all_saved")
async def load_all_saved():
    await tm.cm.load_all_saved()
    logger.opt(colors=True).success(
        f"Succesfully loaded the following configs: <w>{list(tm.cm.list_cached())}</w>"
    )


@router.post("/remove_file")
async def remove_file(file_name: str):
    try:
        tm.cm.remove(file_name=file_name)
        logger.success(f"Cleared config file {file_name} from config files directory.")
        return {"cached": tm.cm.list_cached(), "saved": tm.cm.list_saved()}

    except Exception as err:
        logger.error(err.__repr__())


@router.get("/download_file")
async def download_file(file_name: str):
    file_path = tm.cm.configs_path + file_name
    return FileResponse(file_path)


@router.get("/view_macro")
async def view_macro(file_name: str):
    msg = tm.cm.get_config_obj(file_name=file_name)._display_converted_macro_list()
    print(msg)
    return tm.cm.get_config_obj(file_name=file_name)._converted_macro_dict
