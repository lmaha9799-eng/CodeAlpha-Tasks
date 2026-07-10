import os
import re
import json
import urllib.request
import streamlit as st
import anthropic
from google import genai
from music21 import converter
from datetime import datetime

OUTPUT_PATH = "generated_music"
os.makedirs(OUTPUT_PATH, exist_ok=True)

st.set_page_config(page_title="AI Music Generator", page_icon="🎵", layout="centered")

st.markdown("""
<style>
    .stApp { background-color: #0f0f1a; color: #e0e0e0; }
    h1 { color: #a78bfa; font-size: 2rem !important; }
    .stButton > button {
        background: linear-gradient(135deg, #7c3aed, #4f46e5);
        color: white; border: none; border-radius: 10px;
        padding: 0.6rem 2rem; font-size: 1rem; font-weight: 600; width: 100%;
    }
    .stButton > button:hover { opacity: 0.85; }
    .stSelectbox > div, .stTextInput > div > div {
        background-color: #1e1e2e !important;
        border: 1px solid #3b3b5c !important;
        border-radius: 8px !important; color: #e0e0e0 !important;
    }
    .abc-box {
        background: #1e1e2e; border: 1px solid #3b3b5c;
        border-radius: 10px; padding: 1rem;
        font-family: monospace; font-size: 0.85rem;
        color: #a5f3fc; white-space: pre-wrap;
        max-height: 300px; overflow-y: auto;
    }
    .success-box {
        background: #052e16; border: 1px solid #16a34a;
        border-radius: 10px; padding: 1rem; color: #86efac; margin: 0.5rem 0;
    }
    .info-card {
        background: #1e1e2e; border: 1px solid #3b3b5c;
        border-radius: 10px; padding: 1rem; margin: 0.5rem 0;
    }
    .tag {
        display: inline-block; background: #3b2d8a; color: #c4b5fd;
        border-radius: 20px; padding: 2px 12px; font-size: 0.8rem; margin: 2px;
    }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


def get_client():
    # Looks for GEMINI_API_KEY in environment variables or session state
    api_key = os.environ.get("GEMINI_API_KEY") or st.session_state.get("api_key", "")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def clean_abc_notation(text: str) -> str:
    """
    Cleans the AI-generated text to extract valid ABC notation.
    Removes markdown code blocks, conversational prefixes/suffixes,
    and returns only the ABC content starting from the 'X:' reference number.
    """
    if not text:
        return ""
    
    # Remove markdown code blocks if present
    text = re.sub(r'```(?:abc)?\s*(.*?)\s*```', r'\1', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Look for the start of ABC notation (starts with the reference header X:)
    match = re.search(r'(X:\s*\d+.*)', text, flags=re.DOTALL)
    if match:
        abc_content = match.group(1).strip()
        # Clean any trailing garbage or extra markdown closing block if regex got greedy
        abc_content = re.sub(r'```.*', '', abc_content).strip()
        return abc_content
        
    return text.strip()


def get_available_gemini_models(client):
    try:
        models = []
        for m in client.models.list():
            name = m.name
            if name.startswith("models/"):
                name = name[7:]
            # We want standard Gemini text models that support generateContent
            if "gemini" in name:
                supported = getattr(m, "supported_methods", [])
                if any("generateContent" in method for method in supported):
                    models.append(name)
        if models:
            return sorted(list(set(models)))
    except Exception:
        pass
    # Fallback default models if list fails
    return ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-1.5-pro"]


def generate_abc(client, genre, mood, tempo, style, key, bars, extra="", model="gemini-2.0-flash"):
    prompt = f"""You are an expert music composer. Generate a complete, valid ABC notation music piece.

Parameters:
- Genre: {genre}
- Mood: {mood}
- Tempo: {tempo}
- Style/Instrument: {style}
- Key: {key}
- Length: {bars} bars
{f'- Extra instructions: {extra}' if extra else ''}

Strict rules:
- Output ONLY the ABC notation, no explanation, no markdown, no backticks
- Start with X:1
- Include T:, M:, L:, Q:, K: headers
- Write exactly {bars} bars of musical content
- Use correct ABC notation syntax with barlines and proper note values
- Make it musically interesting with varied rhythms and melodies
"""
    response = client.models.generate_content(
        model=model,
        contents=prompt,
    )
    raw_text = response.text.strip() if response.text else ""
    return clean_abc_notation(raw_text)


def generate_abc_with_claude(client, genre, mood, tempo, style, key, bars, extra="", model="claude-3-5-sonnet-latest"):
    prompt = f"""You are an expert music composer. Generate a complete, valid ABC notation music piece.

Parameters:
- Genre: {genre}
- Mood: {mood}
- Tempo: {tempo}
- Style/Instrument: {style}
- Key: {key}
- Length: {bars} bars
{f'- Extra instructions: {extra}' if extra else ''}

Strict rules:
- Output ONLY the ABC notation, no explanation, no markdown, no backticks
- Start with X:1
- Include T:, M:, L:, Q:, K: headers
- Write exactly {bars} bars of musical content
- Use correct ABC notation syntax with barlines and proper note values
- Make it musically interesting with varied rhythms and melodies
"""
    message = client.messages.create(
        model=model,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )
    raw_text = message.content[0].text.strip()
    return clean_abc_notation(raw_text)


def generate_abc_with_groq(api_key, genre, mood, tempo, style, key, bars, extra="", model="llama-3.3-70b-versatile"):
    prompt = f"""You are an expert music composer. Generate a complete, valid ABC notation music piece.

Parameters:
- Genre: {genre}
- Mood: {mood}
- Tempo: {tempo}
- Style/Instrument: {style}
- Key: {key}
- Length: {bars} bars
{f'- Extra instructions: {extra}' if extra else ''}

Strict rules:
- Output ONLY the ABC notation, no explanation, no markdown, no backticks
- Start with X:1
- Include T:, M:, L:, Q:, K: headers
- Write exactly {bars} bars of musical content
- Use correct ABC notation syntax with barlines and proper note values
- Make it musically interesting with varied rhythms and melodies
"""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Groq/Python"
    }
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    
    try:
        req = urllib.request.Request(
            url, 
            data=json.dumps(data).encode("utf-8"), 
            headers=headers, 
            method="POST"
        )
        
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            raw_text = res_data["choices"][0]["message"]["content"].strip()
            return clean_abc_notation(raw_text)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        raise Exception(f"Groq API Error {e.code}: {err_body}")
    except Exception as e:
        raise Exception(f"Groq Request failed: {e}")


def abc_to_midi(abc_text, filename):
    temp_abc = os.path.join(OUTPUT_PATH, "temp_conv.abc")
    with open(temp_abc, "w") as f:
        f.write(abc_text)
    try:
        score = converter.parse(temp_abc)
        midi_path = os.path.join(OUTPUT_PATH, filename)
        score.write("midi", fp=midi_path)
        os.remove(temp_abc)
        return midi_path
    except Exception as e:
        if os.path.exists(temp_abc):
            os.remove(temp_abc)
        raise e

# ── UI ─────────────────────────────────────────────────────────────────────────
st.markdown("# 🎵 AI Music Generator")
st.markdown("Generate original music compositions using AI — no training required.")

# Provider selector
provider = st.selectbox("🤖 AI Provider", ["Gemini", "Groq", "Anthropic (Claude)"])

# API Key handling based on provider
api_key = ""
if provider == "Gemini":
    default_key = st.session_state.get("gemini_api_key", "") or os.environ.get("GEMINI_API_KEY", "")
    with st.expander("🔑 Gemini API Key Settings", expanded=not default_key):
        api_key = st.text_input("Gemini API Key", value=default_key, type="password", placeholder="AIzaSy...")
        if api_key != st.session_state.get("gemini_api_key", ""):
            st.session_state["gemini_api_key"] = api_key
            # Clear cached models list when the API key changes
            st.session_state["gemini_models"] = []
elif provider == "Groq":
    default_key = st.session_state.get("groq_api_key", "") or os.environ.get("GROQ_API_KEY", "")
    with st.expander("🔑 Groq API Key Settings", expanded=not default_key):
        api_key = st.text_input("Groq API Key (100% Free)", value=default_key, type="password", placeholder="gsk_...")
        if api_key != st.session_state.get("groq_api_key", ""):
            st.session_state["groq_api_key"] = api_key
else:
    default_key = st.session_state.get("anthropic_api_key", "") or os.environ.get("ANTHROPIC_API_KEY", "")
    with st.expander("🔑 Anthropic API Key Settings", expanded=not default_key):
        api_key = st.text_input("Anthropic API Key", value=default_key, type="password", placeholder="sk-ant-...")
        if api_key != st.session_state.get("anthropic_api_key", ""):
            st.session_state["anthropic_api_key"] = api_key

# Model selection based on provider
selected_model = ""
with st.expander("⚙️ Advanced Settings", expanded=False):
    if provider == "Gemini":
        gemini_models = st.session_state.get("gemini_models", [])
        if not gemini_models and api_key:
            try:
                # Query available models for this specific API key
                temp_client = genai.Client(api_key=api_key)
                gemini_models = get_available_gemini_models(temp_client)
                st.session_state["gemini_models"] = gemini_models
            except Exception:
                pass
        
        # Fallback to defaults if query failed or empty
        if not gemini_models:
            gemini_models = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-1.5-pro"]

        selected_model = st.selectbox(
            "🤖 Gemini Model",
            gemini_models,
            index=0,
            help="Select the Gemini model. Only models supported by your API key and region are listed."
        )
    elif provider == "Groq":
        selected_model = st.selectbox(
            "🤖 Groq Model",
            ["llama-3.3-70b-versatile", "mixtral-8x7b-32768", "gemma2-9b-it"],
            index=0,
            help="Select the Groq model. All models are 100% free with very generous limits."
        )
    else:
        selected_model = st.selectbox(
            "🤖 Claude Model",
            ["claude-3-5-sonnet-latest", "claude-3-5-haiku-latest"],
            index=0,
            help="Select the Anthropic Claude model."
        )

st.markdown("---")

col1, col2 = st.columns(2)

with col1:
    genre = st.selectbox("🎼 Genre", [
        "Classical", "Jazz", "Blues", "Folk", "Baroque",
        "Romantic", "Minimalist", "Cinematic"
    ])
    mood = st.selectbox("🌈 Mood", [
        "Calm", "Happy", "Melancholic", "Dramatic",
        "Energetic", "Mysterious", "Hopeful", "Tense"
    ])
    key = st.selectbox("🎹 Key", [
        "C major", "G major", "D major", "F major",
        "A minor", "E minor", "D minor", "B minor"
    ])

with col2:
    style = st.selectbox("🎸 Instrument style", [
        "Piano solo", "String quartet", "Guitar", "Orchestral",
        "Violin solo", "Flute and piano", "Jazz ensemble"
    ])
    tempo = st.selectbox("⏱ Tempo", ["Slow", "Medium", "Fast", "Very fast"])
    bars = st.slider("📏 Number of bars", min_value=8, max_value=32, value=16, step=4)

extra = st.text_input("✏️ Additional instructions (optional)",
                      placeholder="e.g. start with a gentle arpeggio, include a key change...")

if st.button("✨ Generate Music"):
    if not api_key:
        st.error(f"Please enter your {provider} API key above.")
    else:
        with st.spinner(f"🎵 {provider} is composing your music..."):
            try:
                if provider == "Gemini":
                    client = genai.Client(api_key=api_key)
                    abc_text = generate_abc(client, genre, mood, tempo, style, key, bars, extra, selected_model)
                elif provider == "Groq":
                    abc_text = generate_abc_with_groq(api_key, genre, mood, tempo, style, key, bars, extra, selected_model)
                else:
                    client = anthropic.Anthropic(api_key=api_key)
                    abc_text = generate_abc_with_claude(client, genre, mood, tempo, style, key, bars, extra, selected_model)

                st.markdown("### 📝 Generated ABC Notation")
                st.markdown(f'<div class="abc-box">{abc_text}</div>', unsafe_allow_html=True)

                # 🎼 Interactive Sheet Music & Audio Player
                st.markdown("### 🎼 Play & View Sheet Music")
                
                # Escape characters in abc_text for JavaScript template literal embedding
                escaped_abc = abc_text.replace('\\', '\\\\').replace('`', '\\`').replace('$', '\\$')
                
                player_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="utf-8">
                    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/abcjs/6.2.2/abcjs-audio.css" />
                    <script src="https://cdnjs.cloudflare.com/ajax/libs/abcjs/6.2.2/abcjs-basic-min.js" type="text/javascript"></script>
                    <style>
                        body {{
                            background-color: #0f0f1a;
                            color: #e0e0e0;
                            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                            margin: 0;
                            padding: 0px;
                        }}
                        #paper {{
                            background: #1e1e2e;
                            border: 1px solid #3b3b5c;
                            border-radius: 10px;
                            padding: 15px;
                            margin-bottom: 15px;
                            overflow-x: auto;
                        }}
                        #audio-controls {{
                            background: #1e1e2e;
                            border: 1px solid #3b3b5c;
                            border-radius: 10px;
                            padding: 10px;
                        }}
                        /* Color adjustments for Dark Mode */
                        .abcjs-note {{ fill: #a78bfa !important; }}
                        .abcjs-beam-path {{ fill: #a78bfa !important; }}
                        .abcjs-beam {{ stroke: #a78bfa !important; }}
                        .abcjs-staff {{ stroke: #4b5563 !important; stroke-width: 1.5; }}
                        .abcjs-bar {{ stroke: #c4b5fd !important; stroke-width: 2; }}
                        .abcjs-clef {{ fill: #c4b5fd !important; }}
                        .abcjs-key-signature {{ fill: #c4b5fd !important; }}
                        .abcjs-meter {{ fill: #c4b5fd !important; }}
                        .abcjs-lyric {{ fill: #9ca3af !important; }}
                        svg {{
                            background: transparent !important;
                            display: block;
                            margin: 0 auto;
                        }}
                        .abcjs-audio-midi-selection {{
                            display: none !important;
                        }}
                        .abcjs-inline-audio {{
                            background: #1e1e2e !important;
                            border: none !important;
                            border-radius: 8px !important;
                        }}
                        .abcjs-inline-audio .abcjs-btn {{
                            background: #3b2d8a !important;
                            border: 1px solid #4f46e5 !important;
                            color: #e0e0e0 !important;
                            border-radius: 6px !important;
                        }}
                        .abcjs-inline-audio .abcjs-btn:hover {{
                            background: #4f46e5 !important;
                        }}
                    </style>
                </head>
                <body>
                    <div id="paper"></div>
                    <div id="audio-controls"></div>

                    <script type="text/javascript">
                        var abc = `{escaped_abc}`;
                        
                        try {{
                            var visualObj = ABCJS.renderAbc("paper", abc, {{
                                responsive: "resize",
                                add_classes: true
                            }});

                            if (ABCJS.synth.supportsAudio()) {{
                                var synthControl = new ABCJS.synth.SynthController();
                                synthControl.load("#audio-controls", null, {{
                                    displayLoop: true,
                                    displayRestart: true,
                                    displayPlay: true,
                                    displayProgress: true,
                                    displayWarp: true
                                }});

                                var createSynth = new ABCJS.synth.CreateSynth();
                                createSynth.init({{ visualObj: visualObj[0] }}).then(function () {{
                                    synthControl.setTune(visualObj[0], false).then(function () {{
                                        console.log("Audio synth ready");
                                    }}).catch(function (error) {{
                                        console.warn("Audio synth error: ", error);
                                    }});
                                }}).catch(function (error) {{
                                    console.warn("Audio init error: ", error);
                                }});
                            }} else {{
                                document.getElementById("audio-controls").innerHTML = "<p style='color:#ef4444;'>Web Audio API is not supported in this browser.</p>";
                            }}
                        }} catch (e) {{
                            console.error("Rendering error: ", e);
                            document.getElementById("paper").innerHTML = "<p style='color:#ef4444;'>Could not render sheet music notation: " + e.message + "</p>";
                        }}
                    </script>
                </body>
                </html>
                """
                import streamlit.components.v1 as components
                components.html(player_html, height=450, scrolling=True)

                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                abc_filename = f"{genre.lower()}_{mood.lower()}_{timestamp}.abc"
                abc_path = os.path.join(OUTPUT_PATH, abc_filename)
                with open(abc_path, "w") as f:
                    f.write(abc_text)

                st.markdown("### 🎹 MIDI File")
                try:
                    midi_filename = f"{genre.lower()}_{mood.lower()}_{timestamp}.mid"
                    midi_path = abc_to_midi(abc_text, midi_filename)

                    with open(midi_path, "rb") as f:
                        midi_bytes = f.read()

                    st.markdown('<div class="success-box">✅ MIDI generated successfully!</div>',
                                unsafe_allow_html=True)
                    st.download_button(
                        label="⬇️ Download MIDI file",
                        data=midi_bytes,
                        file_name=midi_filename,
                        mime="audio/midi"
                    )
                    st.markdown(
                        '<div class="info-card">🎧 <b>Play with:</b> VLC · MuseScore · GarageBand · '
                        '<a href="https://www.onlinemiditools.com/play-midi-online/" target="_blank">'
                        'Online MIDI Player</a></div>',
                        unsafe_allow_html=True
                    )

                except Exception as e:
                    st.warning(f"MIDI conversion failed: {e}")
                    st.info("Convert ABC notation at: https://abc.rectanglered.com/")

                with open(abc_path, "rb") as f:
                    st.download_button(
                        label="⬇️ Download ABC notation",
                        data=f.read(),
                        file_name=abc_filename,
                        mime="text/plain"
                    )

                st.markdown(f"""
                <div style="margin-top:1rem">
                    <span class="tag">{genre}</span>
                    <span class="tag">{mood}</span>
                    <span class="tag">{tempo}</span>
                    <span class="tag">{style}</span>
                    <span class="tag">{key}</span>
                    <span class="tag">{bars} bars</span>
                </div>
                """, unsafe_allow_html=True)

            except Exception as e:
                err_msg = str(e)
                if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "quota" in err_msg.lower():
                    st.error(f"Generation failed: {e}")
                    st.warning(
                        "💡 **Tip for Rate Limits (429 Error):**\n\n"
                        "You have exceeded your free tier rate limit or daily quota for the selected model. "
                        "To fix this, you can:\n"
                        "1. Open **⚙️ Advanced Settings** above and switch to another model, such as **gemini-1.5-flash** or **gemini-2.0-flash-lite**.\n"
                        "2. Wait a minute before trying again.\n"
                        "3. Ensure your Gemini API key has billing enabled if you require higher limits."
                    )
                else:
                    st.error(f"Generation failed: {e}")

st.markdown("---")
midi_files = [f for f in os.listdir(OUTPUT_PATH) if f.endswith(".mid")] if os.path.exists(OUTPUT_PATH) else []
if midi_files:
    st.markdown("### 📂 Previous compositions")
    for fname in sorted(midi_files, reverse=True)[:5]:
        fpath = os.path.join(OUTPUT_PATH, fname)
        with open(fpath, "rb") as f:
            st.download_button(
                label=f"⬇️ {fname}",
                data=f.read(),
                file_name=fname,
                mime="audio/midi",
                key=fname
            )