import os
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=API_KEY)

app = FastAPI()
connected_devices: dict[str, WebSocket] = {}


def parse_device_command(user_text: str) -> dict:
    prompt = (
        f"User ne kaha: '{user_text}'. "
        "Sirf ek valid JSON object do bina kisi extra text ke. "
        "Format: {\"target\": \"hp_laptop\" ya \"none\", "
        "\"action\": \"open_url\" ya \"open_app\" ya \"chat\", "
        "\"value\": \"url ya app name ya short reply\"}."
    )
    try:
        res = client.models.generate_content(
            model="gemini-3.5-flash-lite",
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
        #log { margin-top: 20px; background: #1e1e1e; padding: 12px; border-radius: 8px; min-height: 120px; }
      </style>
    </head>
    <body>
      <h2>JARVIS Multi-Device Link</h2>
      <input id="cmd" type="text" placeholder="Likho ya bolo: Laptop par YouTube par lofi songs chalao" />
      <div class="row">
        <button id="micBtn" onclick="startVoice()">Mic</button>
        <button onclick="sendCmd()">Send</button>
      </div>
      <div id="log">Connecting...</div>
      <script>
        const ws = new WebSocket(`ws://${location.host}/ws/vivo_phone`);
        const log = document.getElementById("log");
        ws.onopen = () => log.innerHTML += "<br>Vivo Phone connected!";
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
            alert("Is browser mein voice input supported nahi hai.");
            return;
          }
          const rec = new SpeechRec();
          rec.lang = "en-IN";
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

            if parsed.get("target") == "hp_laptop" and "hp_laptop" in connected_devices:
                await connected_devices["hp_laptop"].send_text(json.dumps(parsed))
                await websocket.send_text(f"Laptop ko bhej diya: {parsed.get('value')}")
            else:
                reply_res = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=f"Hinglish mein short jawab do: {msg}",
                )
                await websocket.send_text(reply_res.text or "Done!")
    except WebSocketDisconnect:
        connected_devices.pop(device_id, None)
        print(f"[DISCONNECTED] {device_id}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8001, reload=False)
