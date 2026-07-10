import json
import os
import anthropic
from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer('all-MiniLM-L6-v2')

# Topics our chatbot is designed to handle
VALID_TOPICS = [
    "device", "phone", "battery", "charger", "charging", "screen", "display",
    "wifi", "bluetooth", "internet", "network", "connection", "software", "update",
    "password", "account", "login", "camera", "storage", "memory", "app",
    "notification", "settings", "reset", "backup", "speaker", "microphone",
    "fingerprint", "warranty", "support", "repair", "broken", "slow", "crash",
    "location", "gps", "hotspot", "vpn", "virus", "security", "data", "sync",
    "transfer", "cable", "usb", "sd card", "sim", "nfc", "volume", "sound",
    "keyboard", "touchscreen", "heating", "temperature", "driver", "install",
    "uninstall", "reboot", "restart", "freeze", "stuck", "lag", "dark mode",
    "brightness", "resolution", "language", "region", "accessibility", "parental"
]

def is_relevant_question(user_input):
    text = user_input.lower()
    return any(topic in text for topic in VALID_TOPICS)

def load_faqs():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    faq_path = os.path.join(base_dir, 'data', 'faqs.json')
    with open(faq_path, 'r') as f:
        data = json.load(f)
    return data['faqs']

def get_best_match(user_input, threshold=0.5):
    # Step 1: Check if question is even tech-related
    if not is_relevant_question(user_input):
        return (
            "⚠️ This question doesn't seem related to tech product support. "
            "Please ask about your device, software, connectivity, battery, warranty, or similar topics.",
            0.0,
            "invalid"
        )

    faqs = load_faqs()
    faq_questions = [faq['question'] for faq in faqs]
    faq_answers = [faq['answer'] for faq in faqs]

    # Step 2: Embed and match
    faq_embeddings = model.encode(faq_questions, convert_to_tensor=True)
    user_embedding = model.encode(user_input, convert_to_tensor=True)
    scores = util.cos_sim(user_embedding, faq_embeddings)[0]
    best_index = scores.argmax().item()
    best_score = scores[best_index].item()

    if best_score >= threshold:
        return faq_answers[best_index], best_score, "faq"
    else:
        # Step 3: Falls through to Claude for edge cases
        claude_response = ask_claude(user_input)
        return claude_response, best_score, "claude"

def ask_claude(user_input):
    client = anthropic.Anthropic(api_key="YOUR_CLAUDE_API_KEY_HERE")
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=300,
        system="You are a helpful tech product support assistant. Answer the user's question clearly and concisely in 2-3 sentences.",
        messages=[{"role": "user", "content": user_input}]
    )
    return message.content[0].text