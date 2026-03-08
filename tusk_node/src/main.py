import sys, os
import uvicorn
import getopt

sys.path.insert(0, os.getcwd())

if __name__ == "__main__":

    # ------------------- Configuring REST_POT -------------------#
    """Cannot configure TEST_MODE within main as setting of TEST_MODE is not accesible
    across all files! See rest_service.py for TEST_MODE setting."""

    try:
        opts, args = getopt.getopt(
            args=sys.argv[1:], shortopts="tp:", longopts=["test", "port="]
        )

    except getopt.GetoptError as err:
        print(err)
        sys.exit(2)

    REST_PORT = 8000

    for opt, arg in opts:
        if opt in ("-p", "--port"):
            REST_PORT = int(arg)
        else:
            pass

    # ------------------- Starting FastAPI APP -------------------------#

    print(f"Starting web app. Browse the root at http://localhost:{REST_PORT}")
    print(f"or for Swagger (open API spec), http://localhost:{REST_PORT}/docs")

    uvicorn.run(
        "tusk_node.src.rest_service:app", host="0.0.0.0", port=REST_PORT, reload=False
    )
