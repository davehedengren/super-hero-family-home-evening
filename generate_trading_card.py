#!/usr/bin/env python3
import os
import base64
from io import BytesIO
from PIL import Image
from openai import OpenAI
import requests

# --- Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    # Consider using python-dotenv for consistency if you adopt it elsewhere
    # from dotenv import load_dotenv
    # load_dotenv()
    # OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    # if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable not set.")

client = OpenAI(api_key=OPENAI_API_KEY)
IMAGE_MODEL = "gpt-image-1"  # Switched from DALL-E 3 to GPT-Image-1
OUTPUT_DIR = "static/images/trading_cards"
CARD_WIDTH = 300 # pixels
CARD_QUALITY = 85 # For JPEG

def create_trading_card_image(hero_profile, api_key=None):
    """
    Generates a 1950s style trading card image for a hero and saves it.

    Args:
        hero_profile (dict): A dictionary containing hero details like
                             name, description, and abilities.
        api_key (str): OpenAI API key to use. If None, uses global client.

    Returns:
        str: The relative path to the saved image, or None if generation failed.
    """
    if not hero_profile or "hero_name" not in hero_profile:
        print("Error: Invalid hero profile provided.")
        return None

    # Use provided API key or fall back to global client
    if api_key:
        image_client = OpenAI(api_key=api_key)
    else:
        image_client = client

    hero_name = hero_profile.get("hero_name", "Unknown Hero")
    
    # Get hero details
    description = hero_profile.get("description", "A mysterious hero.")
    abilities = hero_profile.get("abilities", [])
    abilities_str = ", ".join(abilities)
    if not abilities_str:
        abilities_str = "various amazing powers"
    
    # Extract detailed info for enhanced image generation
    gender = hero_profile.get("gender", "")
    age = hero_profile.get("age", "")
    real_age = hero_profile.get("real_age", age)  # Use real_age if available, fallback to age
    real_name = hero_profile.get("real_name", "")
    
    # Get physical appearance details from family member data
    hair_color = hero_profile.get("hair_color", "")
    eye_color = hero_profile.get("eye_color", "")
    favorite_colors = hero_profile.get("favorite_colors", "")
    glasses = hero_profile.get("glasses", False)
    
    # The description now includes appearance details, so use it directly
    # But enhance with age and physical appearance information for better accuracy
    age_description = ""
    if real_age or age:
        age_to_use = real_age or age
        try:
            age_num = int(age_to_use)
            if age_num <= 5:
                age_description = f" This is a {age_num}-year-old child, so draw them with appropriate youthful features and proportions."
            elif age_num <= 10:
                age_description = f" This is a {age_num}-year-old child, so draw them with appropriate youthful features and proportions."
            elif age_num <= 13:
                age_description = f" This is a {age_num}-year-old child, so draw them with appropriate youthful features and proportions."
            elif age_num <= 17:
                age_description = f" This is a {age_num}-year-old teenager, so draw them with appropriate teenage features."
            elif age_num <= 25:
                age_description = f" This is a {age_num}-year-old young adult."
            elif age_num <= 30:
                age_description = f" This is a {age_num}-year-old young adult."
            elif age_num <= 50:
                age_description = f" This is a {age_num}-year-old adult."
            else:
                age_description = f" This is a {age_num}-year-old mature adult."
        except (ValueError, TypeError):
            pass
    
    # Add physical appearance details
    appearance_details = ""
    if hair_color:
        appearance_details += f" They have {hair_color} hair."
    if eye_color:
        appearance_details += f" Their eyes are {eye_color}."
    if glasses:
        appearance_details += f" They wear glasses."
    if favorite_colors:
        appearance_details += f" Their costume should incorporate their favorite colors: {favorite_colors}."
    
    image_description = description + age_description + appearance_details

    # Crafting the prompt for DALL-E
    # Focusing on key visual elements and the 1950s trading card style.
    # Keep it concise for DALL-E 3 (max 4000 chars, but shorter is often better)
    prompt = (
        f"Vintage 1950s superhero trading card of '{hero_name}'. "
        f"The hero's appearance and pose: {image_description}. "
        f"Visually hint at these abilities: {abilities_str}. "
        f"Overall card style: Classic retro comic art, bold colors, aged paper texture. Design for a portrait aspect ratio. "
        f"Composition: The hero should be the central focus, full figure visible, not cut off. "
        f"Text elements: The hero's name '{hero_name}' should be integrated stylistically at the top, in a clear, vintage font. "
        f"Also include a retro-styled panel or box clearly displaying a brief list of abilities. " 
        f"Ensure all elements are well-composed and fit naturally on the card without appearing cramped or cut off. Prioritize clear, appealing artwork and legible text if possible. "
        f"Ensure all heroes are modestly dressed, not wearing inappropriately revealing or too tight clothing."
    )
    
    # Truncate prompt if too long (DALL-E 3 limit is 4000, but good to be safe)
    max_prompt_length = 3800 # Leaving some buffer
    if len(prompt) > max_prompt_length:
        print(f"Warning: Prompt for {hero_name} was too long ({len(prompt)} chars) and will be truncated.")
        # Simple truncation, might need smarter summarization for long descriptions/abilities
        excess = len(prompt) - max_prompt_length
        prompt = prompt[:-(excess + 3)] + "..."

    print(f"\nGenerating trading card for: {hero_name}")
    print(f"  Prompt (first 100 chars): {prompt[:100]}...")

    try:
        response = image_client.images.generate(
            model=IMAGE_MODEL,
            prompt=prompt,
            n=1 # Generate one image
            # No response_format parameter, allow default behavior which seems to be b64_json for gpt-image-1
        )
        
        image_b64 = response.data[0].b64_json # Expect b64_json directly
        if not image_b64:
            print(f"Error: No b64_json image data received from API for {hero_name}.")
            return None

        image_bytes = base64.b64decode(image_b64)
        image = Image.open(BytesIO(image_bytes))

        # Prepare filename and path
        safe_filename_base = "".join(c if c.isalnum() or c in (' ', '_', '-') else '' for c in hero_name).rstrip().replace(" ", "_")
        if not safe_filename_base:
            safe_filename_base = "hero_card"
        img_filename = f"{safe_filename_base}_card.jpg"
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        img_path_full = os.path.join(OUTPUT_DIR, img_filename)

        # Resize and save
        aspect_ratio = image.height / image.width
        new_height = int(CARD_WIDTH * aspect_ratio)
        resized_image = image.resize((CARD_WIDTH, new_height), Image.Resampling.LANCZOS)
        
        resized_image.save(img_path_full, format="JPEG", quality=CARD_QUALITY, optimize=True)
        print(f"  Successfully saved trading card to: {img_path_full}")
        
        # Return a path relative to the 'static' directory for web serving
        web_path = os.path.join("images/trading_cards", img_filename).replace("\\", "/")
        return web_path

    except Exception as e:
        print(f"Error generating or saving trading card for {hero_name}: {e}")
        return None

if __name__ == '__main__':
    # Example usage (for testing this script directly)
    print("Testing trading card generation...")
    # Ensure OPENAI_API_KEY is set in your environment
    if not OPENAI_API_KEY:
        print("Please set your OPENAI_API_KEY environment variable to test.")
    else:
        # Ensure the client is initialized within this scope if not already global and configured
        # client = OpenAI(api_key=OPENAI_API_KEY) # Already global in the script

        sample_hero = {
            "hero_name": "Captain Calculator",
            "description": "A brilliant mathematician who solves crimes with numbers and equations.",
            "abilities": ["Lightning-fast calculations", "Geometric precision attacks", "Predicts villain moves with probability"],
            "catchphrase": "Time to crunch some numbers!"
        }
        card_path = create_trading_card_image(sample_hero)
        if card_path:
            print(f"Test card generated: {card_path}")
        else:
            print("Test card generation failed.") 