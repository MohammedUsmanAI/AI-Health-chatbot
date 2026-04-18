# voice_of_the_doctor.py
from dotenv import load_dotenv
import os
import platform
import subprocess

load_dotenv()
ELEVEN_KEY = os.getenv("ELEVENLABS_API_KEY")

# gTTS fallback
def tts_with_gtts(text, lang="hi", out_path="reply.mp3"):
    from gtts import gTTS
    tts = gTTS(text=text, lang=lang)
    tts.save(out_path)
    return out_path

# ElevenLabs modern usage
def tts_with_elevenlabs(text, out_path="reply.mp3", voice_id=None, model_id="eleven_multilingual_v2"):
    """
    Returns filepath to saved mp3.
    voice_id: optional. If None, default voice id below is used.
    """
    if ELEVEN_KEY is None:
        raise ValueError("ELEVENLABS_API_KEY not set in .env")

    try:
        from elevenlabs import ElevenLabs
    except Exception as e:
        raise RuntimeError("elevenlabs package not installed or failed to import") from e

    client = ElevenLabs(api_key=ELEVEN_KEY)

    # default voice id (example). You can change to a voice id from your ElevenLabs dashboard.
    default_voice = "pNInz6obpgDQGcFmaJgB"  # example (Adam). Replace if you have a preferred voice id.
    vid = voice_id or default_voice

    # The convert method returns an iterable of bytes — write them to file
    response = client.text_to_speech.convert(voice_id=vid, model_id=model_id, text=text)

    with open(out_path, "wb") as f:
        for chunk in response:
            f.write(chunk)

    return out_path

# helper to play locally (optional)
def play_file(filepath):
    os_name = platform.system()
    try:
        if os_name == "Darwin":
            subprocess.run(["afplay", filepath])
        elif os_name == "Windows":
            subprocess.run(['powershell', '-c', f'(New-Object Media.SoundPlayer "{filepath}").PlaySync();'])
        else:
            # linux
            subprocess.run(["ffplay", "-nodisp", "-autoexit", filepath], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

# unified function that chooses engine
def text_to_speech(input_text, language_code="hi", prefer="eleven", out="reply.mp3"):
    """
    prefer: "eleven" or "gtts"
    language_code: 'en','hi','kn','ta','te'
    """
    # If user picks Indian languages, gTTS generally gives native language voices.
    try:
        if prefer == "eleven":
            # Use ElevenLabs for English or if key present
            if language_code != "en":
                # for non-English, fallback to gTTS for better support
                return tts_with_gtts(input_text, lang=language_code, out_path=out)
            else:
                return tts_with_elevenlabs(text=input_text, out_path=out)
        else:
            return tts_with_gtts(input_text, lang=language_code, out_path=out)
    except Exception as e:
        # fallback to gTTS if ElevenLabs fails
        try:
            return tts_with_gtts(input_text, lang=language_code, out_path=out)
        except Exception as e2:
            raise RuntimeError("Both ElevenLabs and gTTS failed: " + str(e) + " | " + str(e2))
