import os
import re
from typing import Optional, Dict
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

# Get API Key from environment
api_key = os.getenv("OPENAI_API_KEY")

# Initialize the OpenAI client safely
# If api_key is None, we'll use a placeholder to avoid the OpenAIError at startup
# and our call_model function will handle the Mock Mode logic.
client = OpenAI(api_key=api_key or "no-key-provided")

"""
Before submitting the assignment, describe here in a few sentences what you would have built next if you spent 2 more hours on this project:
If I spent two more hours, I would implement:
1. Robust JSON parsing for the Judge and Concept outputs to allow for more structured UI feedback.
2. A 'Parent Dashboard' mode where the judge's reasoning is displayed separately from the child's story.
3. Integration of DALL-E 3 to generate an illustration for each of the three concepts, allowing the child to pick their favorite story visually.
4. Voice synthesis (TTS) to allow the app to read the story aloud with different character voices.
"""

def call_model(prompt: str, mock_response: Optional[str] = None, max_tokens=3000, temperature=0.1) -> str:
    """
    Calls the OpenAI API (v1.0+) with a fallback mock response if the API key is missing or invalid.
    """
    # Check if the key is effectively missing
    if not api_key:
        print("\n--- [WARNING: Running in Mock Mode (No API Key found)] ---")
        return mock_response or "MOCK RESPONSE: The API key is missing. I'm pretending to be a helpful story assistant."

    try:
        resp = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content or ""
    except Exception as e:
        # If it's a quota error or other API error, we still fall back to mock
        print(f"\n--- [ERROR: API call failed: {e}] ---")
        return mock_response or "MOCK RESPONSE: An error occurred, falling back to mock data."

def get_concepts(user_input: str) -> str:
    """
    Phase 1: Concept Generation (The Brainstormer)
    Generates 3 distinct story seeds for the user's request.
    """
    prompt = f"""
    You are a creative children's story brainstormer. The user wants a story about: "{user_input}"
    Generate 3 distinct, creative bedtime story concepts suitable for children aged 5-10.
    
    Each concept must include:
    - Concept Number: (1, 2, or 3)
    - Title: A catchy name.
    - Hook: One sentence explaining the core plot.
    - Dynamic Themes: 3 key themes.
    
    Format EXACTLY as:
    CONCEPT 1: [Title] | [Hook] | [Themes]
    CONCEPT 2: [Title] | [Hook] | [Themes]
    CONCEPT 3: [Title] | [Hook] | [Themes]
    """
    
    mock = """
CONCEPT 1: The Great Sunflower Seed Heist | Captain Fluff-Nose the space hamster leads his crew to the Moon to find the Golden Seed. | Bravery, Teamwork, Discovery
CONCEPT 2: The Hamster's Zero-G Gym | A group of hamsters accidentally turns their spaceship's gravity off. | Adaptability, Humor, Perseverance
CONCEPT 3: Message from the Martian Mice | A lonely space hamster receives a mysterious squeak-code from Mars. | Friendship, Innovation, Curiosity
    """
    
    return call_model(prompt, mock_response=mock)

def judge_concepts(user_input: str, concepts: str) -> str:
    """
    Phase 2: Judicial Selection (The Balanced Parent)
    Evaluates safety and quality, then picks a winner.
    """
    prompt = f"""
    You are a 'Balanced Parent' judge. You are reviewing story concepts for a {user_input} story.
    Target Audience: Ages 5-10.
    
    Concepts:
    {concepts}
    
    1. Check for safety: If any concept contains violence, horror, or inappropriate content, reject it.
    2. If all are safe, pick the BEST concept (1, 2, or 3).
    3. Provide 1-2 'Expansion Tips' for the storyteller.
    
    Return EXACTLY in this format:
    WINNER: [1, 2, or 3]
    TIPS: [Your tips]
    
    If unsafe, return: REJECTED: [Reason]
    """
    
    mock = "WINNER: 1\nTIPS: Make Captain Fluff-Nose very brave but slightly clumsy for comic relief."
    
    return call_model(prompt, mock_response=mock)

def generate_story(concept_details: str, tips: str) -> str:
    """
    Phase 3: Final Expansion (The Storyteller)
    Expands the selected concept into a full bedtime story.
    """
    prompt = f"""
    You are a professional children's storyteller. 
    Write a 300-500 word bedtime story based on this specific concept:
    {concept_details}
    
    Judge's Guidance: {tips}
    
    Requirements:
    - Target Audience: Ages 5-10.
    - Strictly adhere to the characters and species mentioned in the concept.
    - Use a 3-act structure: Setup, Challenge, Resolution.
    - Use vocabulary appropriate for a 7-year-old.
    - Ensure a happy and gentle ending.
    """
    
    mock = """
    Once upon a time, Captain Fluff-Nose the space hamster looked at the moon...
    [This is a mock story...]
    The end.
    """
    
    return call_model(prompt, mock_response=mock)

def parse_concepts(concepts_raw: str) -> Dict[int, str]:
    """Helper to parse the concepts string into a dictionary."""
    found = {}
    for i in [1, 2, 3]:
        match = re.search(f"CONCEPT {i}: (.*?)(?=CONCEPT {i+1}|$)", concepts_raw, re.S)
        if match:
            found[i] = match.group(1).strip()
    return found

def main():
    print("--- Welcome to the Hippocratic AI Bedtime Story Generator ---")
    user_input = input("What kind of story do you want to hear? ")
    
    # 1. Concept Generation
    print("\n[Phase 1] Brainstorming ideas...")
    concepts_raw = get_concepts(user_input)
    concept_dict = parse_concepts(concepts_raw)
    print("\n--- Generated Concepts ---")
    for i, detail in concept_dict.items():
        print(f"{i}. {detail}")
    
    # 2. Judicial Selection
    print("\n[Phase 2] Judging for safety and quality...")
    verdict = judge_concepts(user_input, concepts_raw)
    print("\n--- Judge's Verdict ---")
    print(verdict)
    
    if "REJECTED" in verdict:
        print("\nI'm sorry, I can only tell safe and happy bedtime stories!")
        return

    # 3. Extract Winner and Tips
    winner_match = re.search(r"WINNER: (\d)", verdict)
    tips_match = re.search(r"TIPS: (.*)", verdict, re.S)
    
    winner_idx = int(winner_match.group(1)) if winner_match else 1
    tips = tips_match.group(1) if tips_match else "Focus on a gentle tone."
    
    chosen_concept = concept_dict.get(winner_idx, "A fun adventure story.")

    # 4. Story Expansion
    print(f"\n[Phase 3] Expanding Concept {winner_idx}...")
    final_story = generate_story(chosen_concept, tips)
    
    print("\n--- FINAL STORY ---")
    print(final_story)

if __name__ == "__main__":
    main()
