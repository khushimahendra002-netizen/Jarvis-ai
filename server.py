import os
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
client = genai.Client(api_key=API_KEY)

app = FastAPI()
connected_devices: dict[str, WebSocket] = {}


def parse_device_command(user_text: str) -> dict:
    prompt = (
        f"User ne kaha: '{user_text}'. "
        "Sirf ek valid JSON object do bina kisi extra text ke. "
        "Agar user clearly laptop par koi website ya app kholne ko kahe toh target 'hp_laptop' rakho, "
        "warna target 'none' aur action 'chat' rakho. "
        "Format: {\"target\": \"hp_laptop\" ya \"none\", "
        "\"action\": \"open_url\" ya \"open_app\" ya \"chat\", "
        "\"value\": \"url ya app name ya short reply\"}."
    )
    try:
        res = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        return json.loads(res.text)
    except Exception:
        return {"target": "none", "action": "chat", "value": "Command samajh nahi aaya."}


@app.get("/")
async def phone_controller_ui():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>JARVIS Link</title>
      <style>
        body { font-family: sans-serif; background: #111; color: #fff; padding: 20px; }
        input { width: 100%; padding: 12px; font-size: 16px; margin-bottom: 10px; border-radius: 8px; border: none; box-sizing: border-box; }
        .row { display: flex; gap: 10px; }
        button { flex: 1; padding: 12px; font-size: 16px; background: #ff4da6; color: #fff; border: none; border-radius: 8px; }
        #micBtn { background: #333; }
        #log { margin-top: 20px; background: #1e1e1e; padding: 12px; border-radius: 8px; min-height: 140px; }
      </style>
    </head>
    <body>
      <h2>JARVIS Multi-Device Link</h2>
      <input id="cmd" type="text" placeholder="Yahan likho: Hello JARVIS" />
      <div class="row">
        <button id="micBtn" onclick="startVoice()">Mic</button>
        <button onclick="sendCmd()">Send</button>
      </div>
      <div id="log">Connecting...</div>
      <script>
        const proto = location.protocol === "https:" ? "wss" : "ws";
        const ws = new WebSocket(`${proto}://${location.host}/ws/vivo_phone`);
        const log = document.getElementById("log");
        ws.onopen = () => log.innerHTML += "<br>Connected to JARVIS!";
        ws.onclose = () => log.innerHTML += "<br>Connection band ho gaya. Page refresh karo.";
        ws.onmessage = (e) => log.innerHTML += "<br><b>JARVIS:</b> " + e.data;

        function sendCmd() {
          const val = document.getElementById("cmd").value.trim();
          if (!val) return;
          ws.send(val);
          log.innerHTML += "<br><b>Tu:</b> " + val;
          document.getElementById("cmd").value = "";
        }

        function startVoice() {
          const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
          if (!SpeechRec) {
            alert("Is browser mein voice input supported nahi hai. Type karke bhejo.");
            return;
          }
          const rec = new SpeechRec();
          rec.lang = "en-IN";
          rec.onerror = (err) => {
            log.innerHTML += "<br><b>Mic error:</b> " + err.error + " (Type karke bhej do)";
          };
          rec.onresult = (event) => {
            document.getElementById("cmd").value = event.results[0][0].transcript;
            sendCmd();
          };
          rec.start();
        }
      </script>
    </body>
    </html>
    """
    return HTMLResponse(html)


@app.websocket("/ws/{device_id}")
async def websocket_endpoint(websocket: WebSocket, device_id: str):
    await websocket.accept()
    connected_devices[device_id] = websocket
    print(f"[LINKED] {device_id} connected.")
    try:
        while True:
            msg = await websocket.receive_text()
            parsed = parse_device_command(msg)

            if (
                parsed.get("target") == "hp_laptop"
                and parsed.get("action") in ("open_url", "open_app")
                and "hp_laptop" in connected_devices
            ):
                await connected_devices["hp_laptop"].send_text(json.dumps(parsed))
                await websocket.send_text(f"Laptop ko bhej diya: {parsed.get('value')}")
            else:
                reply_res = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=f"Hinglish mein short aur helpful jawab do: {msg}",
                )
                await websocket.send_text(reply_res.text or "Done!")
    except WebSocketDisconnect:
        connected_devices.pop(device_id, None)
        print(f"[DISCONNECTED] {device_id}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8001, reload=False)
