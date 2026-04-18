# gradio_app.py
from dotenv import load_dotenv
import os
import gradio as gr
from brain_of_the_doctor import encode_image, analyze_image_with_query
from voice_of_the_patient import transcribe_with_groq
from voice_of_the_doctor import text_to_speech

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env")

SYSTEM_PROMPT = """You are a multilingual professional doctor.
You can understand and reply in English, Hindi, Kannada, Tamil, Telugu, or Hinglish.
Be concise (1-2 sentences) and empathetic."""

def process_inputs(audio_filepath, image_filepath, language_code):
    # debug prints to terminal
    print("DEBUG: audio_filepath:", audio_filepath)
    print("DEBUG: image_filepath:", image_filepath)
    print("DEBUG: language_code:", language_code)

    speech_text = ""
    doctor_reply = ""
    out_audio = None

    # Transcribe audio if provided
    if audio_filepath:
        try:
            speech_text = transcribe_with_groq(
                stt_model="whisper-large-v3",
                audio_filepath=audio_filepath,
                GROQ_API_KEY=GROQ_API_KEY
            )
        except Exception as e:
            print("Transcription error:", e)
            return f"Error in transcription: {e}", "Error", None

    # Prepare prompt for image analysis + speech content
    prompt = f"""{SYSTEM_PROMPT}

    Patient has spoken in {language_code} language.
    Patient says: {speech_text or "No speech provided."}

    Please reply in {language_code} language only.
     simple words that a normal person can understand.
    If the user selected Hindi, Kannada, Tamil, Telugu or Hinglish, reply completely in that language."""


    # Analyze image if exists
    if image_filepath:
        try:
            encoded = encode_image(image_filepath)
            doctor_reply = analyze_image_with_query(query=prompt, model="meta-llama/llama-4-scout-17b-16e-instruct", encoded_image=encoded)
        except Exception as e:
            print("Image analysis error:", e)
            return speech_text or "No speech", f"Error analyzing image: {e}", None
    else:
        if speech_text:
            doctor_reply = "Please upload an image for visual analysis."
        else:
            doctor_reply = "No input provided."

    # Convert doctor's reply to speech
    try:
        # choose engine: prefer 'eleven' for English, use gTTS for other languages
        prefer_engine = "eleven" if language_code == "en" else "gtts"
        out_audio = text_to_speech(input_text=doctor_reply, language_code=language_code, prefer=prefer_engine, out="final_reply.mp3")
    except Exception as e:
        print("TTS error:", e)
        return speech_text, doctor_reply, None

    return speech_text, doctor_reply, out_audio

iface = gr.Interface(
    fn=process_inputs,
    inputs=[
        gr.Audio(sources=["microphone"], type="filepath", label="🎤 Record Voice (allow mic)"),
        gr.Image(type="filepath", label="📸 Upload Image"),
       gr.Dropdown(
    choices=[
        ("English","en"),
        ("Hindi","hi"),
        ("Kannada","kn"),
        ("Tamil","ta"),
        ("Telugu","te"),
        ("Hinglish","hi-en")
    ],
    value="en",
    label="Language"
)
    ], 
    outputs=[
        gr.Textbox(label="Speech to Text"),
        gr.Textbox(label="Doctor's Response"),
        gr.Audio(label="AI Voice Reply", type="filepath")
    ],
    title="AI Doctor (Vision + Voice)",
    description="Upload an image and speak — app will transcribe, analyze image and respond (multilingual)."
)

if __name__ == "__main__":
    iface.launch(debug=True)

