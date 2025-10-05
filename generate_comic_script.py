#!/usr/bin/env python3
import os
import json
import random
import datetime
import argparse
import re # Import re for regex operations
from openai import OpenAI
import jinja2

# --- Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    # Fallback for testing if you don't want to set env var every time
    # Note: In production, always use environment variables or a secure secret manager.
    # from dotenv import load_dotenv
    # load_dotenv()
    # OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    # if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable not set. Please set it before running the script.")

client = OpenAI(api_key=OPENAI_API_KEY)
MODEL_NAME = "gpt-5"  # Note: GPT-5 is not yet available from OpenAI 
PROMPT_TEMPLATE_FILE = "prompt_comic_generation.jinja2"
HERO_PROFILES_DIR = "hero_profiles"
COMIC_SCRIPTS_DIR = "comic_scripts"
NUM_HEROES_FOR_SCRIPT = 3

def load_and_select_heroes(num_to_select=3):
    """Loads hero profiles from JSON files and selects a team."""
    if not os.path.exists(HERO_PROFILES_DIR):
        print(f"Error: Hero profiles directory '{HERO_PROFILES_DIR}' not found.")
        return []

    profile_files = [f for f in os.listdir(HERO_PROFILES_DIR) if f.endswith(".json")]
    if not profile_files:
        print(f"No hero profiles found in '{HERO_PROFILES_DIR}'.")
        return []

    loaded_profiles = []
    for filename in profile_files:
        filepath = os.path.join(HERO_PROFILES_DIR, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                profile_data = json.load(f)
                # Basic validation: ensure it has a hero_name
                if "hero_name" in profile_data:
                    loaded_profiles.append(profile_data)
                else:
                    print(f"Warning: Skipping profile '{filename}' due to missing 'hero_name'.")
        except json.JSONDecodeError:
            print(f"Warning: Could not decode JSON from '{filename}'. Skipping.")
        except Exception as e:
            print(f"Warning: Error loading profile '{filename}': {e}. Skipping.")

    if not loaded_profiles:
        print("No valid hero profiles were loaded.")
        return []

    if len(loaded_profiles) <= num_to_select:
        print(f"Using all {len(loaded_profiles)} available hero profiles.")
        return loaded_profiles
    else:
        print(f"Randomly selecting {num_to_select} heroes from {len(loaded_profiles)} available profiles.")
        return random.sample(loaded_profiles, num_to_select)

def load_student_names(filepath="student_names.txt"):
    """Loads student names from a file, shuffles them, and returns a list."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            names = [line.strip() for line in f if line.strip()]
        if not names:
            print(f"Warning: {filepath} is empty or contains no valid names.")
            return []
        random.shuffle(names) # Shuffle for random assignment
        print(f"Loaded {len(names)} student names: {names}")
        return names
    except FileNotFoundError:
        print(f"Warning: Student names file '{filepath}' not found. Cannot assign student names.")
        return []

def extract_characters_from_script(script_text):
    """Extracts character names from the CHARACTERS: block of a script."""
    characters = []
    in_characters_section = False
    # Regex to capture the character name, which might be complex
    # Assumes character names are typically all caps or mixed case before a colon
    char_line_regex = re.compile(r"^\s*([^:]+?)\s*:") 

    for line in script_text.splitlines():
        stripped_line = line.strip()
        if stripped_line.startswith("CHARACTERS:"):
            in_characters_section = True
            continue
        if in_characters_section:
            if (not stripped_line or 
                stripped_line.startswith("SETTING:") or 
                stripped_line.startswith("[SCENE START]") or 
                stripped_line.startswith("TITLE:") or 
                stripped_line.startswith("CAST LIST:")):
                break
            # Try to match "Character Name: Description" first
            match = char_line_regex.match(line) 
            if match:
                # Only take the part before potential descriptive text for the name key
                characters.append(match.group(1).strip())
            elif stripped_line: # If no colon, but line has content, assume it's a simple character name
                characters.append(stripped_line)
    print(f"Extracted characters from script: {characters}")
    return characters

def generate_script_from_heroes(selected_heroes, conflict_description="", api_key=None):
    """Generates a comic script from selected hero profiles and optional conflict."""
    print(f"Generating script for {len(selected_heroes)} heroes...")
    
    # Use provided API key or fall back to global client
    if api_key:
        script_client = OpenAI(api_key=api_key)
    else:
        script_client = client
    
    try:
        template_loader = jinja2.FileSystemLoader(searchpath=".")
        template_env = jinja2.Environment(loader=template_loader)
        template = template_env.get_template(PROMPT_TEMPLATE_FILE)
    except jinja2.exceptions.TemplateNotFound:
        print(f"Error: Prompt template file '{PROMPT_TEMPLATE_FILE}' not found.")
        return None
    except Exception as e:
        print(f"Error loading Jinja2 template: {e}")
        return None

    # Prepare hero data for the template
    hero_profiles_str = ""
    for i, hero in enumerate(selected_heroes, 1):
        hero_profiles_str += f"\n--- HERO {i} ---\n"
        hero_profiles_str += f"Hero Name: {hero.get('hero_name', 'Unknown')}\n"
        hero_profiles_str += f"Real Name: {hero.get('real_name', 'Unknown')}\n"
        hero_profiles_str += f"Age: {hero.get('age', 'Unknown')}\n"
        hero_profiles_str += f"Gender: {hero.get('gender', 'Unknown')}\n"
        hero_profiles_str += f"Description: {hero.get('description', 'Unknown')}\n"
        if hero.get('origin_story'):
            hero_profiles_str += f"Origin Story: {hero.get('origin_story')}\n"
        hero_profiles_str += f"Abilities: {', '.join(hero.get('abilities', []))}\n"
        hero_profiles_str += f"Catchphrase: {hero.get('catchphrase', 'Unknown')}\n"

    rendered_prompt = template.render(
        hero_profiles_summary=hero_profiles_str,
        conflict_description=conflict_description,
        num_heroes=len(selected_heroes)
    )

    # Debug preview of what we send to the model
    try:
        preview = rendered_prompt[:2000]
        suffix = "... [TRIMMED]" if len(rendered_prompt) > 2000 else ""
        print("[DEBUG] generate_script_from_heroes: prompt preview (first 2k chars)\n" + preview + suffix)
    except Exception as _e:
        pass

    print(f"Sending request to OpenAI API (model: {MODEL_NAME}) for script generation...")
    try:
        print(f"[DEBUG] generate_script_from_heroes: invoking OpenAI with {len(selected_heroes)} hero(es)")
        response = script_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a professional scriptwriter. Output ONLY the script in the requested format. Do NOT ask clarifying questions. Use the exact provided heroes and make cheerful assumptions if anything is ambiguous. Include real names in parentheses after character names when they speak (if available)."},
                {"role": "user", "content": rendered_prompt}
            ]
            # Note: GPT-5 only supports temperature=1.0 (default), so we don't specify it
        )
        
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            script_content = response.choices[0].message.content
            print("Successfully generated comic script.")
            try:
                print("[DEBUG] generate_script_from_heroes: script preview (first 400 chars)\n" + script_content[:400])
            except Exception as _e:
                pass
            return script_content
        else:
            print("Error: No content in LLM response or unexpected response structure.")
            return None

    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return None

def generate_script(specific_conflict=None):
    """Generates a comic script using selected hero profiles and OpenAI LLM."""
    print("Loading and selecting hero profiles...")
    selected_heroes = load_and_select_heroes()
    if not selected_heroes:
        print("No hero profiles selected. Exiting script generation.")
        return

    # Load student names to pass to the prompt
    student_names = load_student_names()
    if not student_names:
        print("Warning: No student names loaded. The LLM will not be able to assign roles to specific students.")
        # Optionally, provide a default list or handle this case as an error
        # For now, we'll pass an empty list or None, and the prompt will need to be robust.
        # student_names = [] # Or handle as an error condition if required

    # Combine hero details into a string for the prompt
    hero_details_for_prompt = ""
    for i, hero in enumerate(selected_heroes):
        hero_details_for_prompt += f"Hero {i+1}:\n"
        hero_details_for_prompt += f"  Name: {hero.get('hero_name', 'N/A')}\n"
        hero_details_for_prompt += f"  Description: {hero.get('description', 'N/A')}\n"
        hero_details_for_prompt += f"  Abilities: {', '.join(hero.get('abilities', []))}\n"
        hero_details_for_prompt += f"  Catchphrase: {hero.get('catchphrase', 'N/A')}\n"
        if 'gender' in hero: # Include gender if available
            hero_details_for_prompt += f"  Gender: {hero.get('gender')}\n"
        hero_details_for_prompt += "\n"

    print(f"Loading prompt template from {PROMPT_TEMPLATE_FILE}...")
    try:
        template_loader = jinja2.FileSystemLoader(searchpath=".")
        template_env = jinja2.Environment(loader=template_loader)
        template = template_env.get_template(PROMPT_TEMPLATE_FILE)
    except jinja2.exceptions.TemplateNotFound:
        print(f"Error: Prompt template file '{PROMPT_TEMPLATE_FILE}' not found.")
        return
    except Exception as e:
        print(f"Error loading Jinja2 template: {e}")
        return

    rendered_prompt = template.render(
        hero_profiles_summary=hero_details_for_prompt,
        num_heroes=len(selected_heroes),
        conflict_description=specific_conflict, # Pass the conflict to the template
        student_names_list=student_names # Pass the list of student names
    )

    print(f"Sending request to OpenAI API (model: {MODEL_NAME}) for comic script generation...")
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                # The persona is largely in the prompt, but a system message can reinforce general behavior.
                {"role": "system", "content": "You are a creative assistant tasked with writing a play script based on the provided hero profiles and instructions. Adhere to the requested format."},
                {"role": "user", "content": rendered_prompt}
            ]
            # No JSON mode here, as we expect a text script
        )
        
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            comic_script_text = response.choices[0].message.content
            
            # The LLM is now responsible for student assignments and cast list format.
            # Python script will no longer modify the dialogue or insert cast list.
            comic_script_text_final = comic_script_text

            # --- Save the script ---
            # The save_script function in the original file already prints the script.
            # We will call it directly with the LLM's output.
            # The generate_script function should return this text for the main block to save.
            
            print("\n--- Comic Script (as received from LLM) ---")
            print(comic_script_text_final)
            
            return comic_script_text_final
        else:
            print("Error: No content in LLM response or unexpected response structure for comic script.")
            print(f"Full API Response: {response}")
            return None

    except Exception as e:
        print(f"Error calling OpenAI API for comic script: {e}")
        return None

def save_script(script_text):
    """Saves the generated script to a file and prints it."""
    if not os.path.exists(COMIC_SCRIPTS_DIR):
        os.makedirs(COMIC_SCRIPTS_DIR)
        print(f"Created directory: {COMIC_SCRIPTS_DIR}")

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"comic_script_{timestamp}.txt"
    filepath = os.path.join(COMIC_SCRIPTS_DIR, filename)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(script_text)
        print(f"\nSuccessfully saved comic script to: {filepath}")
    except IOError as e:
        print(f"Error saving comic script to {filepath}: {e}")
    except Exception as e:
        print(f"An unexpected error occurred while saving the script: {e}")
    
    print("\n--- Generated Comic Script ---")
    print(script_text)
    print("----------------------------")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a comic script using superhero profiles.")
    parser.add_argument(
        "-c", "--conflict", 
        type=str, 
        default=None, 
        help="A specific conflict or problem for the heroes to solve. If omitted, the LLM will invent one."
    )
    args = parser.parse_args()

    script_text_output = generate_script(specific_conflict=args.conflict)
    if script_text_output:
        save_script(script_text_output) # save_script is called here with the direct LLM output
    else:
        print("Script generation failed, nothing to save.")

    print("\nComic script generation process finished.") 