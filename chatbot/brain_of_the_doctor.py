# brain_of_the_doctor.py
from dotenv import load_dotenv
import os
import base64
from groq import Groq
from PIL import Image

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in environment. Check .env file")

# Resize helper (keeps aspect ratio)
def ensure_image_size(image_path, max_pixels=33177600):
    img = Image.open(image_path)
    width, height = img.size
    total = width * height
    if total > max_pixels:
        factor = (max_pixels / total) ** 0.5
        new_w = max(1, int(width * factor))
        new_h = max(1, int(height * factor))
        img = img.resize((new_w, new_h), Image.LANCZOS)
        out_path = os.path.join(os.path.dirname(image_path), "resized_" + os.path.basename(image_path))
        img.save(out_path)
        return out_path
    return image_path

def encode_image(image_path):
    image_path = ensure_image_size(image_path)
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def analyze_image_with_query(query, model, encoded_image):
    client = Groq(api_key=GROQ_API_KEY)
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": query},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{encoded_image}"},
                },
            ],
        }
    ]
    chat_completion = client.chat.completions.create(
        messages=messages,
        model=model
    )
    # return as plain text
    return chat_completion.choices[0].message.content
