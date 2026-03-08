import sys, os
import uvicorn
from loguru import logger


if __name__ == "__main__":
    sys.path.insert(0, os.getcwd())

    REST_PORT = 8000
    print(f"Python path: {sys.path}\n\n\n")
    print(f"Starting web app. Browse the root at http://localhost:{REST_PORT}")
    print(f"or for Swagger (open API spec), http://localhost:{REST_PORT}/docs")

    uvicorn.run(
        "tusk_scheduler.src.rest_service:app",
        host="0.0.0.0",
        port=REST_PORT,
        reload=False,
    )
