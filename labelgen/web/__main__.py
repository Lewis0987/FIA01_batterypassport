"""Start the label generator Web UI on 127.0.0.1:8002 (loopback only; no options to change the host).

    .venv\\Scripts\\python.exe -m labelgen.web

Run only when authorized. Settings come from the environment (see labelgen/app/config.py).
"""

import uvicorn

from .app import HOST, PORT, create_app


def main() -> None:
    uvicorn.run(create_app(), host=HOST, port=PORT, proxy_headers=False, server_header=False, log_level="info")


if __name__ == "__main__":
    main()
