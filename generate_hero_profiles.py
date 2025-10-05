#!/usr/bin/env python3
import os
import json
import argparse # Import argparse
import random # Import random
import threading
import concurrent.futures
from openai import OpenAI # Updated import
import jinja2
# from process_gifts import load_and_concatenate_gifts # Not needed for family member generation
from generate_trading_card import create_trading_card_image # Import the new function

# --- Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable not set.")

client = OpenAI(api_key=OPENAI_API_KEY) # Updated client initialization
MODEL_NAME = "gpt-5"  # Note: GPT-5 is not yet available from OpenAI 
PROMPT_TEMPLATE_FILE = "prompt_hero_generation.jinja2"
GIFTS_CSV_FILE = "Gifts (Responses) - Form Responses 1.csv"
HERO_PROFILES_DIR = "hero_profiles"


def generate_profiles_from_family_members(family_members, api_key):
    """Generates superhero profiles from detailed family member data."""
    print(f"Generating {len(family_members)} heroes from detailed family data...")
    
    # Use the provided API key
    temp_client = OpenAI(api_key=api_key)
    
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

    # Format family member data for the prompt
    family_descriptions = []
    for member in family_members:
        desc = f"Name: {member['name']}, Age: {member['age']}, Gender: {member['gender']}"
        if member.get('hair_color'):
            desc += f", Hair: {member['hair_color']}"
        if member.get('eye_color'):
            desc += f", Eyes: {member['eye_color']}"
        if member.get('favorite_colors'):
            desc += f", Favorite Colors: {member['favorite_colors']}"
        desc += f", Skills/Talents: {member['skills']}"
        family_descriptions.append(desc)
    
    family_text = "\n".join(family_descriptions)
    
    # Use the family members' actual genders
    assigned_genders = [member['gender'] for member in family_members]
    print(f"Using actual genders for {len(family_members)} heroes: {assigned_genders}")

    rendered_prompt = template.render(
        gift_descriptions=family_text,
        num_heroes=len(family_members),
        assigned_genders=assigned_genders,
        family_members=family_members  # Pass the full data for more detailed generation
    )

    print(f"Sending request to OpenAI API (model: {MODEL_NAME}) for {len(family_members)} profiles...")
    try:
        response = temp_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON. Create detailed superhero profiles that incorporate the real names and characteristics of the family members."},
                {"role": "user", "content": rendered_prompt}
            ],
            response_format={"type": "json_object"}
            # Note: GPT-5 only supports temperature=1.0 (default), so we don't specify it
        )
        
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            llm_output_str = response.choices[0].message.content
        else:
            print("Error: No content in LLM response or unexpected response structure.")
            return None

    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return None

    print("Received response from LLM for hero profiles. Attempting to parse JSON...")
    try:
        hero_profiles_data_list = json.loads(llm_output_str)
        if not isinstance(hero_profiles_data_list, list):
            parsed_output = json.loads(llm_output_str)
            if isinstance(parsed_output, dict):
                for key, value in parsed_output.items():
                    if isinstance(value, list):
                        hero_profiles_data_list = value
                        print(f"Found list of profiles under key: '{key}'")
                        break
                else:
                    print("Error: LLM output was a JSON object, but no list of profiles found within it.")
                    return None
            else:
                print("Error: LLM output was not a JSON list or a JSON object containing a list.")
                return None

    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from LLM response: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during JSON parsing: {e}")
        return None

    # Generate trading card images for each hero
    print("Generating trading card images for heroes...")
    for i, profile in enumerate(hero_profiles_data_list):
        try:
            # Ensure we have the real name and appearance data from family member data
            if i < len(family_members):
                profile['real_name'] = family_members[i]['name']
                profile['real_age'] = family_members[i]['age']
                profile['real_gender'] = family_members[i]['gender']
                profile['hair_color'] = family_members[i].get('hair_color', '')
                profile['eye_color'] = family_members[i].get('eye_color', '')
                profile['favorite_colors'] = family_members[i].get('favorite_colors', '')
            
            print(f"Generating trading card for {profile.get('hero_name', 'Unknown Hero')}...")
            trading_card_path = create_trading_card_image(profile, api_key)
            if trading_card_path:
                profile["trading_card_image"] = trading_card_path
                print(f"Trading card generated: {trading_card_path}")
            else:
                profile["trading_card_image"] = None
                print(f"Trading card generation failed for {profile.get('hero_name', 'Unknown Hero')}")
        except Exception as e:
            print(f"Error generating trading card for hero {i}: {e}")
            profile["trading_card_image"] = None

    print(f"Successfully generated {len(hero_profiles_data_list)} hero profiles with images.")
    return hero_profiles_data_list


def generate_single_hero(family_member, api_key, progress_callback=None):
    """Generate a single hero from one family member."""
    try:
        temp_client = OpenAI(api_key=api_key)
        
        # Load template
        template_loader = jinja2.FileSystemLoader(searchpath=".")
        template_env = jinja2.Environment(loader=template_loader)
        template = template_env.get_template(PROMPT_TEMPLATE_FILE)
        
        # Format single family member data
        desc = f"Name: {family_member['name']}, Age: {family_member['age']}, Gender: {family_member['gender']}"
        if family_member.get('hair_color'):
            desc += f", Hair: {family_member['hair_color']}"
        if family_member.get('eye_color'):
            desc += f", Eyes: {family_member['eye_color']}"
        if family_member.get('favorite_colors'):
            desc += f", Favorite Colors: {family_member['favorite_colors']}"
        desc += f", Skills/Talents: {family_member['skills']}"
        
        # Generate prompt for single hero
        rendered_prompt = template.render(
            gift_descriptions=desc,
            num_heroes=1,
            assigned_genders=[family_member['gender']],
            family_members=[family_member]
        )
        
        # Call LLM for single hero
        response = temp_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON. Create a detailed superhero profile that incorporates the real name and characteristics of the family member."},
                {"role": "user", "content": rendered_prompt}
            ],
            response_format={"type": "json_object"}
            # Note: GPT-5 only supports temperature=1.0 (default), so we don't specify it
        )
        
        if not (response.choices and response.choices[0].message and response.choices[0].message.content):
            return None
            
        llm_output_str = response.choices[0].message.content
        
        # Parse response
        hero_data = json.loads(llm_output_str)
        profile = None
        
        if isinstance(hero_data, dict):
            # Look for hero profile in the response
            for key, value in hero_data.items():
                if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                    profile = value[0]  # Take first hero
                    break
                elif isinstance(value, dict):
                    profile = value
                    break
            
            # If no nested structure found, use the whole response if it looks like a hero profile
            if profile is None and 'hero_name' in hero_data:
                profile = hero_data
        elif isinstance(hero_data, list) and len(hero_data) > 0 and isinstance(hero_data[0], dict):
            profile = hero_data[0]
        
        # Ensure we have a valid profile dict
        if not isinstance(profile, dict) or 'hero_name' not in profile:
            print(f"❌ Invalid hero profile structure for {family_member['name']}: {llm_output_str[:200]}...")
            return None
        
        # Add family member data
        profile['real_name'] = family_member['name']
        profile['real_age'] = family_member['age']
        profile['real_gender'] = family_member['gender']
        profile['hair_color'] = family_member.get('hair_color', '')
        profile['eye_color'] = family_member.get('eye_color', '')
        profile['favorite_colors'] = family_member.get('favorite_colors', '')
        
        hero_name = profile.get('hero_name', 'Unknown Hero')
        
        # Generate trading card
        if progress_callback:
            progress_callback(f'Drawing {hero_name}\'s portrait...')
            
        trading_card_path = create_trading_card_image(profile, api_key)
        if trading_card_path:
            profile["trading_card_image"] = trading_card_path
            print(f"✅ {hero_name} complete with trading card!")
        else:
            profile["trading_card_image"] = None
            print(f"❌ {hero_name} generated but trading card failed")
        
        # Notify completion
        if progress_callback:
            progress_callback(f'✅ {hero_name} complete!', profile)
            
        return profile
        
    except Exception as e:
        print(f"Error generating hero for {family_member.get('name', 'Unknown')}: {e}")
        return None


def generate_profiles_from_family_members_with_progress(family_members, api_key, progress_callback=None):
    """Generates superhero profiles from detailed family member data with parallel processing."""
    print(f"🚀 Generating {len(family_members)} heroes in parallel...")
    
    if progress_callback:
        progress_callback('Starting parallel hero generation...')
    
    completed_heroes = []
    
    def hero_completion_callback(step, hero_data=None):
        """Callback for individual hero completion"""
        if hero_data:
            completed_heroes.append(hero_data)
            if progress_callback:
                progress_callback(step, hero_data)
        elif progress_callback:
            progress_callback(step)
    
    # Generate all heroes in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(family_members), 6)) as executor:
        # Submit all hero generation tasks
        future_to_member = {
            executor.submit(generate_single_hero, member, api_key, hero_completion_callback): member 
            for member in family_members
        }
        
        # Process completed heroes as they finish
        failed_heroes = []
        for future in concurrent.futures.as_completed(future_to_member):
            member = future_to_member[future]
            try:
                hero_profile = future.result()
                if hero_profile:
                    print(f"🎉 Completed hero for {member['name']}: {hero_profile.get('hero_name', 'Unknown')}")
                else:
                    print(f"❌ Failed to generate hero for {member['name']}")
                    failed_heroes.append(member['name'])
                    if progress_callback:
                        progress_callback(f"❌ Failed to generate hero for {member['name']}")
            except Exception as e:
                print(f"💥 Exception generating hero for {member['name']}: {e}")
                failed_heroes.append(member['name'])
                if progress_callback:
                    progress_callback(f"❌ Error generating {member['name']}: {str(e)[:50]}...")
    
    # Sort completed heroes to match original family member order
    hero_profiles_by_name = {hero.get('real_name'): hero for hero in completed_heroes if hero}
    ordered_heroes = []
    for member in family_members:
        if member['name'] in hero_profiles_by_name:
            ordered_heroes.append(hero_profiles_by_name[member['name']])
    
    if progress_callback:
        if failed_heroes:
            progress_callback(f'⚠️ Generated {len(ordered_heroes)} heroes. Failed: {", ".join(failed_heroes)}')
        else:
            progress_callback(f'🎉 All {len(ordered_heroes)} heroes created successfully!')

    if failed_heroes:
        print(f"⚠️ Generated {len(ordered_heroes)} hero profiles. Failed to generate: {', '.join(failed_heroes)}")
    else:
        print(f"✅ Successfully generated {len(ordered_heroes)} hero profiles with parallel processing!")
    return ordered_heroes


def generate_profiles_from_text(family_strengths_text, num_heroes_to_generate):
    """Generates superhero profiles from user-provided text instead of CSV file."""
    print(f"Generating {num_heroes_to_generate} heroes from family strengths...")
    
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

    # Assign genders in Python before rendering the prompt
    possible_genders = ["male", "female"]
    assigned_genders = [random.choice(possible_genders) for _ in range(num_heroes_to_generate)]
    print(f"Pre-assigned genders for {num_heroes_to_generate} heroes: {assigned_genders}")

    rendered_prompt = template.render(
        gift_descriptions=family_strengths_text,  # Use the user input instead of CSV
        num_heroes=num_heroes_to_generate,
        assigned_genders=assigned_genders
    )

    print(f"Sending request to OpenAI API (model: {MODEL_NAME}) for {num_heroes_to_generate} profiles...")
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON."},
                {"role": "user", "content": rendered_prompt}
            ],
            response_format={"type": "json_object"}
        )
        
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            llm_output_str = response.choices[0].message.content
        else:
            print("Error: No content in LLM response or unexpected response structure.")
            return None

    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return None

    print("Received response from LLM for hero profiles. Attempting to parse JSON...")
    try:
        hero_profiles_data_list = json.loads(llm_output_str)
        if not isinstance(hero_profiles_data_list, list):
            parsed_output = json.loads(llm_output_str)
            if isinstance(parsed_output, dict):
                for key, value in parsed_output.items():
                    if isinstance(value, list):
                        hero_profiles_data_list = value
                        print(f"Found list of profiles under key: '{key}'")
                        break
                else:
                    print("Error: LLM output was a JSON object, but no list of profiles found within it.")
                    return None
            else:
                print("Error: LLM output was not a JSON list or a JSON object containing a list.")
                return None

    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from LLM response: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during JSON parsing: {e}")
        return None

    print(f"Successfully generated {len(hero_profiles_data_list)} hero profiles.")
    return hero_profiles_data_list


def load_and_concatenate_gifts(csv_file):
    """Placeholder function for CSV loading - not used in family member generation"""
    return None

def generate_profiles(num_heroes_to_generate):
    """Generates superhero profiles using OpenAI LLM and saves them to files."""
    print(f"Note: This function is deprecated. Use generate_profiles_from_family_members() instead.")
    print("For CSV-based generation, you would need to implement load_and_concatenate_gifts().")
    return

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

    # Assign genders in Python before rendering the prompt
    possible_genders = ["male", "female"]
    assigned_genders = [random.choice(possible_genders) for _ in range(num_heroes_to_generate)]
    print(f"Pre-assigned genders for {num_heroes_to_generate} heroes: {assigned_genders}")

    rendered_prompt = template.render(
        gift_descriptions=gift_descriptions,
        num_heroes=num_heroes_to_generate, # Pass num_heroes to the template
        assigned_genders=assigned_genders # Pass the list of pre-assigned genders
    )

    print(f"Sending request to OpenAI API (model: {MODEL_NAME}) for {num_heroes_to_generate} profiles with pre-assigned genders...")
    try:
        response = client.chat.completions.create( # Updated API call
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON."},
                {"role": "user", "content": rendered_prompt}
            ],
            response_format={"type": "json_object"} # Request JSON output if model supports it
        )
        
        # Ensure response.choices[0].message.content is not None before processing
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            llm_output_str = response.choices[0].message.content
        else:
            print("Error: No content in LLM response or unexpected response structure.")
            print(f"Full API Response: {response}")
            return

    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return

    print("Received response from LLM for hero profiles. Attempting to parse JSON...")
    try:
        hero_profiles_data_list = json.loads(llm_output_str)
        if not isinstance(hero_profiles_data_list, list):
            # Attempt to see if the LLM returned a JSON object with a key containing the list
            # This is a common way LLMs might wrap list if not explicitly told to return a raw list.
            parsed_output = json.loads(llm_output_str)
            if isinstance(parsed_output, dict):
                # Heuristic: look for a key that has a list value and assume it's the profiles
                for key, value in parsed_output.items():
                    if isinstance(value, list):
                        hero_profiles_data_list = value
                        print(f"Found list of profiles under key: '{key}'")
                        break
                else: # no break
                    print("Error: LLM output was a JSON object, but no list of profiles found within it.")
                    print(f"LLM Output: {llm_output_str}")
                    return        
            else:
                print("Error: LLM output was not a JSON list or a JSON object containing a list.")
                print(f"LLM Output: {llm_output_str}")
                return

    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from LLM response: {e}")
        print(f"LLM Output (first 500 chars): {llm_output_str[:500]}")
        return
    except Exception as e:
        print(f"An unexpected error occurred during JSON parsing: {e}")
        print(f"LLM Output (first 500 chars): {llm_output_str[:500]}")
        return

    if not os.path.exists(HERO_PROFILES_DIR):
        os.makedirs(HERO_PROFILES_DIR)
        print(f"Created directory: {HERO_PROFILES_DIR}")

    print(f"Processing {len(hero_profiles_data_list)} hero profiles...")
    saved_count = 0
    for profile_data in hero_profiles_data_list:
        if not isinstance(profile_data, dict) or "hero_name" not in profile_data:
            print(f"Warning: Skipping invalid profile structure: {profile_data}")
            continue
        
        hero_name = profile_data.get("hero_name", "Unnamed_Hero")
        
        # --- Generate Trading Card Image ---
        print(f"--- Attempting to generate trading card for {hero_name} ---")
        trading_card_path = create_trading_card_image(profile_data) # Pass the whole profile
        if trading_card_path:
            profile_data["trading_card_image"] = trading_card_path # Add image path to profile
            print(f"--- Trading card generated for {hero_name}: {trading_card_path} ---")
        else:
            profile_data["trading_card_image"] = None # Or some placeholder
            print(f"--- Trading card generation failed for {hero_name} ---")
        # --- End Trading Card Image Generation ---

        safe_filename = "".join(c if c.isalnum() or c in (' ', '_', '-') else '' for c in hero_name).rstrip()
        safe_filename = safe_filename.replace(" ", "_") + ".json"
        filepath = os.path.join(HERO_PROFILES_DIR, safe_filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(profile_data, f, indent=4)
            print(f"  Successfully saved profile (with image path if generated): {filepath}")
            saved_count += 1
        except IOError as e:
            print(f"Error saving profile {hero_name} to {filepath}: {e}")
        except Exception as e:
            print(f"An unexpected error occurred while saving {hero_name}: {e}")

    print(f"Finished saving profiles. {saved_count} profiles saved.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate superhero profiles using OpenAI LLM.")
    parser.add_argument(
        "-n", "--num_heroes", 
        type=int, 
        default=3, 
        help="The number of superhero profiles to generate (default: 3)"
    )
    args = parser.parse_args()

    generate_profiles(args.num_heroes) # Pass the argument to the function 