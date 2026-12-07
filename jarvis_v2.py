import os
import time
import uuid
import asyncio
import subprocess
import webbrowser
import edge_tts
import sounddevice as sd
import scipy.io.wavfile as wav
import speech_recognition as sr
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY .env file mein nahi mili!")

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
    """Text print karta hai aur unique temp MP3 se awaaz bajata hai."""
    print(f"JARVIS: {text}")
    unique_name = f"jarvis_{uuid.uuid4().hex[:8]}.mp3"
    mp3_path = os.path.join(os.environ.get("TEMP", os.path.abspath(".")), unique_name)
    asyncio.run(_save_voice(text, mp3_path))
    os.startfile(mp3_path)
    time.sleep(3)


def listen(seconds: int = 5, fs: int = 16000) -> str:
    """Mic se awaaz record karke text mein badalta hai."""
    print(f"\nSun raha hoon... ({seconds} sec bol)")
    recording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype="int16")
    sd.wait()

    wav_path = os.path.join(os.environ.get("TEMP", os.path.abspath(".")), f"in_{uuid.uuid4().hex[:6]}.wav")
    wav.write(wav_path, fs, recording)

    r = sr.Recognizer()
    try:
        with sr.AudioFile(wav_path) as source:
            audio = r.record(source)
        text = r.recognize_google(audio, language="en-IN")
        print(f"Tu: {text}")
        return text
    except Exception:
        return ""
    finally:
        if os.path.exists(wav_path):
            try:
                os.remove(wav_path)
            except OSError:
                pass


def get_working_model() -> str:
    """gemini-3.5-flash-lite use karta hai; zaroorat pade toh valid flash model uthata hai."""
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
    speak("Voice mode ready hai. Bol kar batao kya karna hai?")

    while True:
        user_text = listen(seconds=5)
        if not user_text:
            continue

        if any(word in user_text.lower() for word in ["exit", "bye", "band ho ja", "stop jarvis"]):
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
