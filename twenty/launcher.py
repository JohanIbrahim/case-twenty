"""Start the installed game: pick a free local port, serve the API + built page, open the browser.

This is the program the Start-menu / desktop shortcut runs. Closing its window stops the game.
"""
import os
import socket
import sys
import threading
import time
import webbrowser

PREFERRED_PORT = 8401


def free_port(preferred: int = PREFERRED_PORT) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:   # the usual port is busy: let the OS pick
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def main() -> None:
    import uvicorn
    from twenty.api import app
    from twenty.settings import APP_NAME, data_dir

    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleTitleW(APP_NAME)
        except Exception:
            pass

    port = free_port(int(os.environ.get("API_PORT") or PREFERRED_PORT))
    url = f"http://127.0.0.1:{port}"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                                           loop="asyncio", http="h11", lifespan="on"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):                      # wait up to ~20 s for the server
        if server.started:
            break
        if not thread.is_alive():
            print("The game could not start. Is another copy already running?", flush=True)
            input("Press Enter to close this window.")
            return
        time.sleep(0.1)

    print(flush=True)
    print(f"  {APP_NAME} is running at {url}", flush=True)
    print(f"  Your data: {data_dir()}", flush=True)
    print(flush=True)
    print("  Keep this window open while you play. Close it to stop the game.", flush=True)
    print(flush=True)
    if os.environ.get("CASE_TWENTY_NO_BROWSER") != "1":
        webbrowser.open(url)
    try:
        while thread.is_alive():
            thread.join(0.5)
    except KeyboardInterrupt:
        server.should_exit = True
        thread.join(5)


if __name__ == "__main__":
    main()
