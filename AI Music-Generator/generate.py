"""
generate.py
-----------
Uses Claude API to generate ABC notation music,
then converts it to MIDI using music21.

Usage:
    python generate.py
"""

import os
import re
import anthropic
from music21 import converter, stream
from datetime import datetime

OUTPUT_PATH = "generated_music"
os.makedirs(OUTPUT_PATH, exist_ok=True)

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


def generate_abc_with_claude(genre: str, mood: str, tempo: str, instruments: str) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n❌ Error: ANTHROPIC_API_KEY environment variable is not set.")
        print("Please set it in your environment. Example:")
        print("  Windows Command Prompt:  set ANTHROPIC_API_KEY=your_key")
        print("  Windows PowerShell:      $env:ANTHROPIC_API_KEY=\"your_key\"\n")
        raise ValueError("ANTHROPIC_API_KEY environment variable is missing.")

    client = anthropic.Anthropic(api_key=api_key)

    prompt = f"""You are a music composer. Generate a complete, valid ABC notation music piece with these characteristics:

Genre: {genre}
Mood: {mood}
Tempo: {tempo}
Style: {instruments}

Rules:
- Output ONLY valid ABC notation, nothing else
- Start with X:1
- Include T: (title), M: (meter), L: (note length), Q: (tempo), K: (key)
- Write at least 16 bars of music
- Use proper ABC notation syntax
- Do not include any explanation or text outside the ABC notation

Example format:
X:1
T:My Composition
M:4/4
L:1/8
Q:1/4=120
K:C
|:CDEF GABc|dcba gfed|CDEF GABc|d4 z4:|
"""

    message = client.messages.create(
        model="claude-3-5-sonnet-latest",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )

    raw_text = message.content[0].text.strip()
    return clean_abc_notation(raw_text)


def abc_to_midi(abc_text: str, output_file: str) -> bool:
    try:
        # Write ABC to temp file
        temp_abc = os.path.join(OUTPUT_PATH, "temp.abc")
        with open(temp_abc, "w") as f:
            f.write(abc_text)

        # Parse and convert using music21
        score = converter.parse(temp_abc)
        score.write("midi", fp=output_file)
        os.remove(temp_abc)
        return True
    except Exception as e:
        print(f"[error] MIDI conversion failed: {e}")
        return False


def main():
    print("\n🎵  AI Music Generator — Claude API Edition\n")

    # Get user input
    print("Genre options: classical, jazz, pop, blues, folk")
    genre = input("Genre [classical]: ").strip() or "classical"

    print("\nMood options: happy, melancholic, energetic, calm, dramatic")
    mood = input("Mood [calm]: ").strip() or "calm"

    print("\nTempo options: slow, medium, fast")
    tempo = input("Tempo [medium]: ").strip() or "medium"

    print("\nStyle options: piano solo, string quartet, orchestral, guitar")
    style = input("Style [piano solo]: ").strip() or "piano solo"

    print(f"\n⏳ Generating {genre} {mood} music via Claude API...")

    abc_text = generate_abc_with_claude(genre, mood, tempo, style)

    print("\n📝 Generated ABC Notation:\n")
    print(abc_text)

    # Save ABC file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    abc_file = os.path.join(OUTPUT_PATH, f"{genre}_{mood}_{timestamp}.abc")
    with open(abc_file, "w") as f:
        f.write(abc_text)
    print(f"\n✅  ABC notation saved → {abc_file}")

    # Convert to MIDI
    midi_file = os.path.join(OUTPUT_PATH, f"{genre}_{mood}_{timestamp}.mid")
    print(f"⏳ Converting to MIDI...")
    if abc_to_midi(abc_text, midi_file):
        print(f"✅  MIDI saved → {midi_file}")
        print(f"\n🎧 Open {midi_file} in VLC, MuseScore, or any MIDI player!")
    else:
        print(f"⚠️  MIDI conversion failed. ABC file is still saved at {abc_file}")
        print("    You can convert it at: https://abc.rectanglered.com/")


if __name__ == "__main__":
    main()