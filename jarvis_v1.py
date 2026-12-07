import os
import time
import asyncio
import subprocess
import webbrowser
import edge_tts
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY .env file mein daal pehle.")

client = genai.Client(api_key=API_KEY)


def open_website(url: str) -> str:
    """Browser mein website kholta hai."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"{url} khol diya hai."


def open_laptop_app(app_name: str) -> str:
    """Notepad, calculator, vscode ya explorer kholta hai."""
    target = app_name.lower().strip()
    if "notepad" in target:
        subprocess.Popen(["notepad.exe"])
    elif "calc" in target or "calculator" in target:
        subprocess.Popen(["calc.exe"])
    elif "code" in target or "vscode" in target:
        subprocess.Popen(["code"], shell=True)
    elif "explorer" in target or "files" in target:
        subprocess.Popen(["explorer.exe"])
    else:
        return f"{app_name} ka option nahi hai."
    return f"{app_name} open kar diya hai."


async def _save_voice(text: str, mp3_path: str):
    tts = edge_tts.Communicate(text, voice="en-IN-NeerjaNeural")
    await tts.save(mp3_path)


def speak(text: str):
    print(f"JARVIS: {text}")
    mp3_path = os.path.abspath("jarvis_reply.mp3")
    asyncio.run(_save_voice(text, mp3_path))
    os.startfile(mp3_path)
    time.sleep(2)


def get_working_model() -> str:
    """Pehle gemini-3.5-flash-lite try karega; agar na mile toh list se valid model uthayega."""
    preferred = "gemini-3.5-flash-lite"
    try:
        client.models.generate_content(model=preferred, contents="hi")
        return preferred
    except Exception:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name:
                try:
                    client.models.generate_content(model=name, contents="hi")
                    return name
                except Exception:
                    continue
    return preferred


def main():
    model_name = get_working_model()
    print(f"Active Model: {model_name}")

    config = types.GenerateContentConfig(
        system_instruction=(
            "Tum JARVIS ho, Khushi ke personal AI assistant. "
            "Hinglish mein short aur seedha jawab do. "
            "Website ya app kholne ko bole toh tools call karo."
        ),
        tools=[open_website, open_laptop_app],
    )

    chat = client.chats.create(model=model_name, config=config)
    speak("JARVIS ready hai. Batao kya karna hai?")

    while True:
        user_text = input("\nTu: ").strip()
        if not user_text:
            continue

        if user_text.lower() in ["exit", "quit", "bye", "band ho ja"]:
            speak("Theek hai, baad mein milte hain.")
            break

        try:
            response = chat.send_message(user_text)
            if response.text:
                speak(response.text)
        except Exception as err:
            print(f"Error: {err}")


if __name__ == "__main__":
    main()
