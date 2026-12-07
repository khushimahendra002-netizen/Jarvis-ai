import asyncio
import json
import subprocess
import urllib.parse
import webbrowser
import websockets


def execute_local_action(payload: dict):
    action = payload.get("action", "")
    value = payload.get("value", "").strip()
    low = value.lower()

    if action == "open_url":
        if "youtube.com/results" in low or ("youtube" in low and " " in low and "." not in low):
            query = urllib.parse.quote_plus(low.replace("youtube", "").strip())
            url = f"https://www.youtube.com/results?search_query={query}"
        elif "." not in low and " " in low:
            query = urllib.parse.quote_plus(value)
            url = f"https://www.google.com/search?q={query}"
        else:
            url = value if value.startswith("http") else f"https://{value}"
        webbrowser.open(url)
        print(f"[ACTION] Opened URL: {url}")
    elif action == "open_app":
        if "notepad" in low:
            subprocess.Popen(["notepad.exe"])
        elif "calc" in low:
            subprocess.Popen(["calc.exe"])
        elif "code" in low or "vscode" in low:
            subprocess.Popen(["code"], shell=True)
        print(f"[ACTION] Opened App: {value}")


async def listen_to_server(uri: str = "ws://127.0.0.1:8001/ws/hp_laptop"):
    async with websockets.connect(uri) as ws:
        print("HP Laptop linked with JARVIS server on port 8001!")
        while True:
            raw = await ws.recv()
            data = json.loads(raw)
            execute_local_action(data)


if __name__ == "__main__":
    asyncio.run(listen_to_server())
