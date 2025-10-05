#!/usr/bin/env python3
import os
import json
import re # Import regex
import threading
import time
import hashlib
from flask import Flask, render_template, url_for, abort, request, redirect, session, flash, jsonify
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # For session management

COMIC_SCRIPTS_DIR = "comic_scripts"
HERO_PROFILES_DIR = "hero_profiles"

# Global dict to track hero generation progress
generation_progress = {}

# Hero caching directory
HERO_CACHE_DIR = "hero_cache"

def create_family_hash(family_members):
    """Create a hash from family member data for caching"""
    # Create a normalized string representation of the family
    family_str = ""
    for member in sorted(family_members, key=lambda x: x.get('name', '')):
        member_str = f"{member.get('name', '')}-{member.get('age', '')}-{member.get('gender', '')}-"
        member_str += f"{member.get('hair_color', '')}-{member.get('eye_color', '')}-"
        member_str += f"{member.get('favorite_colors', '')}-{member.get('glasses', False)}-"
        member_str += f"{member.get('skills', '')}"
        family_str += member_str + "|"
    
    # Create MD5 hash
    return hashlib.md5(family_str.encode()).hexdigest()

def save_heroes_to_cache(family_hash, heroes):
    """Save generated heroes to cache"""
    try:
        os.makedirs(HERO_CACHE_DIR, exist_ok=True)
        cache_file = os.path.join(HERO_CACHE_DIR, f"{family_hash}.json")
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(heroes, f, indent=2, ensure_ascii=False)
        print(f"Saved heroes to cache: {cache_file}")
    except Exception as e:
        print(f"Error saving heroes to cache: {e}")

def load_heroes_from_cache(family_hash):
    """Load heroes from cache if they exist"""
    try:
        cache_file = os.path.join(HERO_CACHE_DIR, f"{family_hash}.json")
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as f:
                heroes = json.load(f)
            print(f"Loaded heroes from cache: {cache_file}")
            return heroes
    except Exception as e:
        print(f"Error loading heroes from cache: {e}")
    return None

def extract_character_name_from_line(line):
    """Extracts character name if line is a character definition."""
    match = re.match(r"^([A-Z0-9\s-]+?):\\s", line)
    if match:
        return match.group(1).strip()
    return None

def parse_script_content(raw_content):
    """Parses raw script text into a dictionary with sections and line types."""
    parsed = {
        "TITLE": "[TITLE NOT FOUND]",
        "CHARACTERS_RAW": [], # Store raw character lines for display (original character definitions)
        "ROLE_ASSIGNMENTS_LINES": [], # Store lines from the ROLE ASSIGNMENTS section
        "SETTING": "[SETTING NOT FOUND]",
        "BODY_STRUCTURED": [], # Will hold list of dicts {type, text, character?}
        "ALL_CHARACTER_NAMES": set() # For quick lookup - these are full lines from CHARACTERS section
    }
    lines = raw_content.splitlines()
    current_section_key = None # e.g., CHARACTERS_RAW, SETTING, BODY_STRUCTURED
    # Variable to accumulate multi-line setting text
    accumulating_setting = False

    for line in lines:
        stripped_line = line.strip()
        
        # Determine if this line starts a new major section, to stop accumulating setting text
        is_new_major_section = False
        new_section_keywords = ["TITLE:", "CHARACTERS:", "ROLE ASSIGNMENTS:", "[SCENE START]", "[SCENE END]"]
        if any(stripped_line.startswith(kw) for kw in new_section_keywords):
            is_new_major_section = True
            if accumulating_setting:
                accumulating_setting = False # Stop accumulating if a new section starts
                current_section_key = None # Reset current_section_key so the new section can be processed

        if stripped_line.startswith("TITLE:"):
            parsed["TITLE"] = stripped_line.replace("TITLE:", "", 1).strip()
            current_section_key = None 
            accumulating_setting = False
        elif stripped_line.startswith("CHARACTERS:"):
            current_section_key = "CHARACTERS_RAW"
            accumulating_setting = False
        elif stripped_line.startswith("ROLE ASSIGNMENTS:"):
            current_section_key = "ROLE_ASSIGNMENTS_LINES"
            accumulating_setting = False
        elif stripped_line.startswith("SETTING:"):
            # Take text after "SETTING:" on the first line
            setting_text_on_first_line = stripped_line.replace("SETTING:", "", 1).strip()
            parsed["SETTING"] = setting_text_on_first_line
            current_section_key = "SETTING" # Set mode to SETTING
            # If there was text on the same line as SETTING:, it's part of the setting.
            # If not, subsequent non-empty, non-section lines will be setting.
            if setting_text_on_first_line: 
                accumulating_setting = True # Continue accumulating if there was text on this line
            else:
                # No text on the SETTING: line itself, look for it on next lines
                accumulating_setting = True 
        elif accumulating_setting and current_section_key == "SETTING":
            if stripped_line: # If the line has content and we are in setting mode
                # Append to existing setting text with a space
                parsed["SETTING"] += (" " + stripped_line if parsed["SETTING"] else stripped_line)
            # If line is empty while accumulating_setting, it might be a paragraph break within setting or end of setting.
            # is_new_major_section check handles transitioning out.
            # If an empty line is encountered and it's NOT a new major section, we might choose to stop accumulating setting.
            # For now, only a new major section explicitly stops it, or subsequent parsing logic for BODY_STRUCTURED.
            elif not stripped_line: # Empty line could signify end of multi-line setting if not followed by more setting lines
                accumulating_setting = False # Stop on blank line during setting accumulation for now
                current_section_key = None # Allow it to fall into body or new section next
        elif stripped_line == "[SCENE START]" or stripped_line == "[SCENE END]":
            # Prevent duplicate consecutive scene markers
            if not (parsed["BODY_STRUCTURED"] and \
                    parsed["BODY_STRUCTURED"][-1]["type"] == "direction" and \
                    parsed["BODY_STRUCTURED"][-1]["text"] == stripped_line):
                parsed["BODY_STRUCTURED"].append({"type": "direction", "text": stripped_line})
            current_section_key = "BODY_STRUCTURED"
            accumulating_setting = False
        elif current_section_key == "CHARACTERS_RAW":
            if stripped_line:
                parsed["CHARACTERS_RAW"].append(stripped_line)
                # For ALL_CHARACTER_NAMES, store the name part before a colon if possible,
                # as this is more likely to be the "key" name for matching profiles.
                char_name_match = re.match(r"^([^:]+):", stripped_line)
                if char_name_match:
                    parsed["ALL_CHARACTER_NAMES"].add(char_name_match.group(1).strip())
                else:
                    # If no colon, add the whole line, but this might be less useful for matching
                    parsed["ALL_CHARACTER_NAMES"].add(stripped_line)
        elif current_section_key == "ROLE_ASSIGNMENTS_LINES": # Changed from CAST_LIST_LINES
            if stripped_line: # Each line should be "CHARACTER_NAME: Student Name"
                parsed["ROLE_ASSIGNMENTS_LINES"].append(stripped_line) # Changed from CAST_LIST_LINES
        elif current_section_key == "SETTING":
            # Settings are usually single line, subsequent lines are body
            # If the current line isn't empty, it's the start of the body or a multi-line setting (less common)
            if stripped_line:
                current_section_key = "BODY_STRUCTURED"
                # Re-evaluate this line under BODY_STRUCTURED logic by falling through (or reprocessing, but this is simpler)
                # For now, assume if we are in SETTING and get a new line, it's the body beginning.
                # The line itself will be processed below IF it hits the body logic.
       
        # Body processing needs to happen if current_section_key is BODY_STRUCTURED 
        # OR if it was SETTING and the line wasn't empty (implicitly starting body)
        # OR if no section was hit yet but the line has content.
        if current_section_key == "BODY_STRUCTURED" or \
           (current_section_key == "SETTING" and stripped_line) or \
           (current_section_key is None and stripped_line and not any(stripped_line.startswith(kw) for kw in ["TITLE:", "CHARACTERS:", "ROLE ASSIGNMENTS:", "SETTING:"])): # Changed from CAST LIST
           
            if current_section_key != "BODY_STRUCTURED": # Ensure mode is set if we fell through
                 current_section_key = "BODY_STRUCTURED"

            # Regex for dialogue: captures Character Name, optional (Student Name), and Text
            # Example: DR. PUNS-A-LOT (Spencer): Ha! You're foiled!
            # Example: CAPTAIN CALCULATOR: My calculations say...
            dialogue_pattern = re.compile(r"^\s*([A-Z0-9\s-]+?)\s*(?:\(([^)]+)\))?\s*:(.*)")
            
            line_for_dialogue_check = line.lstrip() # Use lstrip to handle indented dialogue lines
            match = dialogue_pattern.match(line_for_dialogue_check)

            if match:
                char_name_found = match.group(1).strip()
                student_name_found = match.group(2).strip() if match.group(2) else None
                dialogue_text = match.group(3).strip()

                # Verify if char_name_found is one of the known characters,
                # or if it's a generally formatted character name (e.g. all caps)
                # This also helps prevent misidentifying directions like "NOTE: This is important."
                is_known_char = char_name_found in parsed["ALL_CHARACTER_NAMES"]
                is_general_char_format = char_name_found.isupper() and char_name_found not in ["NOTE", "WARNING", "HINT"] # Add other common non-character capitalized words if needed

                if is_known_char or is_general_char_format:
                    parsed["BODY_STRUCTURED"].append({
                        "type": "dialogue",
                        "character": char_name_found,
                        "student": student_name_found, # Store student name if present
                        "text": dialogue_text
                    })
                    # If it's a new character not in CHARACTERS section but speaks, add to ALL_CHARACTER_NAMES
                    # For now, only add if it matches the general char format and isn't already known to avoid polluting with notes
                    if is_general_char_format and not is_known_char:
                         parsed["ALL_CHARACTER_NAMES"].add(char_name_found)
                else: # Did not match dialogue structure, treat as direction
                    if stripped_line: # Any other non-empty line
                         parsed["BODY_STRUCTURED"].append({"type": "direction", "text": line})

            # If not dialogue, it's a direction (parentheses, asterisk, or just plain text)           
            elif stripped_line.startswith("(") and stripped_line.endswith(")"):
                # For directions, we want to keep the original line for its spacing
                parsed["BODY_STRUCTURED"].append({"type": "direction", "text": line}) 
            elif stripped_line.startswith("*") and stripped_line.endswith("*"):
                parsed["BODY_STRUCTURED"].append({"type": "direction", "text": line}) 
            elif stripped_line: # Any other non-empty line in the body section is a direction
                parsed["BODY_STRUCTURED"].append({"type": "direction", "text": line}) 
           
    # Fallback for body if it's empty and other sections exist (simplistic) 
    if not parsed["BODY_STRUCTURED"] and (parsed["TITLE"] != "[TITLE NOT FOUND]" or parsed["SETTING"] != "[SETTING NOT FOUND]"):
        potential_body_lines = []
        # Try to collect lines that aren't part of other sections
        collecting_body = False
        for l in lines:
            if l.strip().startswith("SETTING:"): collecting_body = True; continue
            if l.strip().startswith("TITLE:") or l.strip().startswith("CHARACTERS:"): collecting_body = False; continue
            if collecting_body and l.strip():
                potential_body_lines.append({"type": "direction", "text": l}) # Default to direction
        if potential_body_lines:
            parsed["BODY_STRUCTURED"] = potential_body_lines

    # Ensure ALL_CHARACTER_NAMES is a list for the template if needed, though set is fine for Python logic
    parsed["ALL_CHARACTER_NAMES"] = list(parsed["ALL_CHARACTER_NAMES"])
    return parsed

# New interactive family superhero creation routes
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/enter-strengths')
def enter_strengths():
    return render_template('enter_strengths.html')

def generate_heroes_background(family_members, api_key, session_id):
    """Background function to generate heroes with progress tracking"""
    try:
        print(f"[DEBUG] Starting background generation for session {session_id}")
        print(f"[DEBUG] Number of family members: {len(family_members)}")
        print(f"[DEBUG] Family member names: {[m.get('name') for m in family_members]}")
        print(f"[DEBUG] API key present: {bool(api_key)}, length: {len(api_key) if api_key else 0}")
        
        # Initialize progress tracking
        generation_progress[session_id] = {
            'status': 'generating',
            'total_heroes': len(family_members),
            'completed_heroes': [],
            'current_step': 'Analyzing family strengths...',
            'error': None
        }
        
        # Import here to avoid circular imports
        try:
            print("[DEBUG] Attempting to import generate_profiles_from_family_members_with_progress...")
            from generate_hero_profiles import generate_profiles_from_family_members_with_progress
            print("[DEBUG] Successfully imported progress function")
        except ImportError as e:
            print(f"[DEBUG] Import error: {e}")
            # Fallback to regular function
            from generate_hero_profiles import generate_profiles_from_family_members
            
            def update_progress(step, hero_data=None):
                """Update progress callback"""
                if session_id in generation_progress:
                    generation_progress[session_id]['current_step'] = step
                    if hero_data:
                        generation_progress[session_id]['completed_heroes'].append(hero_data)
            
            # Use regular function if progress version fails
            heroes = generate_profiles_from_family_members(family_members, api_key)
            if heroes:
                generation_progress[session_id]['status'] = 'completed'
                generation_progress[session_id]['completed_heroes'] = heroes
            return
        
        def update_progress(step, hero_data=None):
            """Update progress callback"""
            print(f"Progress update: {step}")
            if session_id in generation_progress:
                generation_progress[session_id]['current_step'] = step
                if hero_data:
                    generation_progress[session_id]['completed_heroes'].append(hero_data)
                    print(f"Hero completed: {hero_data.get('hero_name', 'Unknown')}")
        
        # Generate heroes with progress tracking
        print("[DEBUG] Starting hero generation with progress...")
        print(f"[DEBUG] About to call generate_profiles_from_family_members_with_progress with {len(family_members)} members")
        heroes = generate_profiles_from_family_members_with_progress(family_members, api_key, update_progress)
        
        print(f"[DEBUG] Hero generation returned. Heroes is None: {heroes is None}, Heroes length: {len(heroes) if heroes else 0}")
        
        if heroes:
            print(f"[DEBUG] Generation completed successfully with {len(heroes)} heroes")
            generation_progress[session_id]['status'] = 'completed'
            generation_progress[session_id]['completed_heroes'] = heroes
            
            # Save heroes to cache for future use
            try:
                family_hash = create_family_hash(family_members)
                save_heroes_to_cache(family_hash, heroes)
                print(f"Heroes cached with hash: {family_hash}")
            except Exception as cache_error:
                print(f"Error saving to cache: {cache_error}")
        else:
            print("Generation failed - no heroes returned")
            generation_progress[session_id]['status'] = 'error'
            generation_progress[session_id]['error'] = 'Failed to generate heroes'
            
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Exception in background generation: {e}")
        print(f"Full traceback:\n{error_details}")
        generation_progress[session_id]['status'] = 'error'
        generation_progress[session_id]['error'] = str(e)

@app.route('/generate-heroes', methods=['POST'])
def generate_heroes():
    # Get API key and family member data from form
    api_key = request.form.get('api_key', '').strip()
    
    if not api_key:
        flash('Please provide your OpenAI API key!')
        return redirect(url_for('enter_strengths'))
    
    # Parse family members data
    family_members = []
    form_data = request.form
    
    # Extract member data - Flask converts members[0][name] format
    member_indices = set()
    for key in form_data.keys():
        if key.startswith('members[') and '][' in key:
            index = key.split('[')[1].split(']')[0]
            member_indices.add(int(index))
    
    for i in sorted(member_indices):
        member = {
            'name': form_data.get(f'members[{i}][name]', '').strip(),
            'age': form_data.get(f'members[{i}][age]', '').strip(),
            'gender': form_data.get(f'members[{i}][gender]', '').strip(),
            'hair_color': form_data.get(f'members[{i}][hair_color]', '').strip(),
            'eye_color': form_data.get(f'members[{i}][eye_color]', '').strip(),
            'favorite_colors': form_data.get(f'members[{i}][favorite_colors]', '').strip(),
            'glasses': form_data.get(f'members[{i}][glasses]') == 'true',
            'skills': form_data.get(f'members[{i}][skills]', '').strip()
        }
        
        if member['name'] and member['skills']:  # Basic validation
            family_members.append(member)
    
    if not family_members:
        flash('Please add at least one family member with their details!')
        return redirect(url_for('enter_strengths'))
    
    # Store in session for later use
    session['family_members'] = family_members
    session['api_key'] = api_key
    
    # Check if heroes already exist for this family configuration
    family_hash = create_family_hash(family_members)
    cached_heroes = load_heroes_from_cache(family_hash)
    
    if cached_heroes:
        print(f"Using cached heroes for family hash: {family_hash}")
        session['generated_heroes'] = cached_heroes
        # Still create session ID for consistency
        session_id = session.get('session_id', secrets.token_hex(8))
        session['session_id'] = session_id
        # Skip generation, go directly to hero page with completed heroes
        return redirect(url_for('hero_generation'))
    
    # Create unique session ID for tracking progress
    session_id = session.get('session_id', secrets.token_hex(8))
    session['session_id'] = session_id
    
    # Store family hash for caching after generation
    session['family_hash'] = family_hash
    
    # Start background hero generation
    thread = threading.Thread(target=generate_heroes_background, args=(family_members, api_key, session_id))
    thread.daemon = True
    thread.start()
    
    # Redirect to hero generation page instead of profiles
    return redirect(url_for('hero_generation'))

@app.route('/hero-generation-status')
def hero_generation_status():
    """API endpoint to check hero generation progress"""
    session_id = session.get('session_id')
    print(f"Status check for session: {session_id}")
    
    if not session_id or session_id not in generation_progress:
        print("Session not found in generation_progress")
        return jsonify({'status': 'not_found'})
    
    progress = generation_progress[session_id]
    print(f"Progress status: {progress['status']}")
    
    # Clean up if completed or errored and store in session
    if progress['status'] == 'completed':
        # Don't store full heroes in session (too large for cookies)
        # Instead, they're already cached and we have the family_hash
        print(f"Generated {len(progress['completed_heroes'])} heroes (stored in cache)")
        # Keep the progress for a bit longer in case of page reloads
    
    return jsonify(progress)

@app.route('/test-generation')
def test_generation():
    """Test route to debug generation issues"""
    session_id = session.get('session_id', 'test-session')
    print(f"Test generation for session: {session_id}")
    print(f"Current generation_progress keys: {list(generation_progress.keys())}")
    
    session_heroes = session.get('generated_heroes', [])
    print(f"Heroes in session: {len(session_heroes)}")
    for hero in session_heroes:
        print(f"  - {hero.get('hero_name', 'Unknown')}")
    
    return jsonify({
        'session_id': session_id,
        'heroes_in_session': len(session_heroes),
        'generation_progress_keys': list(generation_progress.keys()),
        'current_progress': generation_progress.get(session_id, 'Not found')
    })

@app.route('/hero-generation')
def hero_generation():
    """Show hero generation progress page."""
    session_id = session.get('session_id')
    generation_in_progress = (session_id and 
                             session_id in generation_progress and 
                             generation_progress[session_id]['status'] == 'generating')
    
    family_members = session.get('family_members', [])
    generated_heroes = session.get('generated_heroes', [])
    
    if not family_members and not generated_heroes:
        flash('No family members found! Please start by adding your family.')
        return redirect(url_for('enter_strengths'))
    
    return render_template('hero_generation.html', 
                         family_members=family_members,
                         generated_heroes=generated_heroes,
                         generation_in_progress=generation_in_progress)

@app.route('/create-conflict')
def create_conflict():
    """Page for creating the adventure conflict."""
    # Load heroes from cache using family_hash instead of session
    family_hash = session.get('family_hash')
    generated_heroes = []
    
    if family_hash:
        generated_heroes = load_heroes_from_cache(family_hash)
    
    if not generated_heroes:
        flash('No heroes found! Please generate heroes first.')
        return redirect(url_for('enter_strengths'))
    
    return render_template('create_conflict.html', heroes=generated_heroes)

@app.route('/select-heroes')
def select_heroes():
    """Show hero selection page for creating adventures."""
    # Load family heroes from cache instead of session
    family_hash = session.get('family_hash')
    family_heroes = []
    if family_hash:
        family_heroes = load_heroes_from_cache(family_hash) or []

    # Load static heroes from profiles directory to act as a "bank" of heroes
    static_heroes_bank = []
    if os.path.exists(HERO_PROFILES_DIR):
        profile_files = [f for f in os.listdir(HERO_PROFILES_DIR) if f.endswith('.json')]
        profile_files.sort()
        for filename in profile_files:
            filepath = os.path.join(HERO_PROFILES_DIR, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Normalize expected keys to keep template access consistent
                    normalized = {
                        'hero_name': data.get('hero_name'),
                        'real_name': data.get('real_name'),
                        'age': data.get('age'),
                        'gender': data.get('gender'),
                        'description': data.get('description'),
                        'abilities': data.get('abilities'),
                        'catchphrase': data.get('catchphrase'),
                        'trading_card_image': data.get('trading_card_image')
                    }
                    static_heroes_bank.append(normalized)
            except Exception as e:
                app.logger.error(f"Error loading static profile {filename}: {e}")

    # Load previously generated family heroes from cache files so they can be re-used
    cached_heroes_bank = []
    if os.path.exists(HERO_CACHE_DIR):
        cache_files = [f for f in os.listdir(HERO_CACHE_DIR) if f.endswith('.json')]
        for cache_filename in cache_files:
            cache_path = os.path.join(HERO_CACHE_DIR, cache_filename)
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    heroes_from_cache = json.load(f)
                    if isinstance(heroes_from_cache, list):
                        for h in heroes_from_cache:
                            if isinstance(h, dict):
                                cached_heroes_bank.append({
                                    'hero_name': h.get('hero_name'),
                                    'real_name': h.get('real_name'),
                                    'age': h.get('age'),
                                    'gender': h.get('gender'),
                                    'description': h.get('description'),
                                    'abilities': h.get('abilities'),
                                    'catchphrase': h.get('catchphrase'),
                                    'trading_card_image': h.get('trading_card_image')
                                })
            except Exception as e:
                app.logger.error(f"Error reading cache file {cache_filename}: {e}")

    # Merge family heroes first, then static bank heroes, avoiding duplicates by hero_name
    def unique_by_name(heroes_list):
        seen = set()
        unique = []
        for h in heroes_list:
            name = h.get('hero_name') or h.get('real_name')
            if name and name not in seen:
                unique.append(h)
                seen.add(name)
        return unique

    combined_heroes = unique_by_name(family_heroes + cached_heroes_bank + static_heroes_bank)

    if not combined_heroes:
        flash('No heroes available yet. Please generate some heroes first.')
        return redirect(url_for('home'))

    # Store the selectable hero bank in session so the create_script handler can map indices
    session['selectable_heroes'] = combined_heroes

    return render_template('select_heroes.html', heroes=combined_heroes)

@app.route('/create-script', methods=['POST'])
def create_script():
    selected_hero_indices = request.form.getlist('selected_heroes')
    conflict = request.form.get('conflict', '').strip()
    try:
        debug_conflict_preview = (conflict[:120] + '...') if len(conflict) > 120 else conflict
        print(f"[DEBUG] /create-script: received selected_hero_indices={selected_hero_indices}, conflict_preview='{debug_conflict_preview}'")
    except Exception as _e:
        pass
    
    if not selected_hero_indices:
        flash('Please select at least one hero!')
        return redirect(url_for('generate_heroes'))
    
    # Get selected heroes from session
    # Prefer the combined bank if available (from /select-heroes), otherwise load from cache
    all_heroes = session.get('selectable_heroes')
    if not all_heroes:
        family_hash = session.get('family_hash')
        if family_hash:
            all_heroes = load_heroes_from_cache(family_hash) or []
        else:
            all_heroes = []
    try:
        print(f"[DEBUG] /create-script: available heroes in bank = {len(all_heroes)}")
        print(f"[DEBUG] /create-script: available hero names = {[h.get('hero_name') for h in all_heroes]}")
    except Exception as _e:
        pass
    selected_heroes = [all_heroes[int(i)] for i in selected_hero_indices if int(i) < len(all_heroes)]
    try:
        print(f"[DEBUG] /create-script: selected heroes count = {len(selected_heroes)}")
        print(f"[DEBUG] /create-script: selected hero names = {[h.get('hero_name') for h in selected_heroes]}")
    except Exception as _e:
        pass
    
    # Generate script using existing logic
    from generate_comic_script import generate_script_from_heroes
    api_key = session.get('api_key')
    print(f"[DEBUG] /create-script: calling generate_script_from_heroes with {len(selected_heroes)} hero(es)")
    script_content = generate_script_from_heroes(selected_heroes, conflict, api_key)
    
    if not script_content:
        flash('Failed to generate script. Please try again!')
        return redirect(url_for('create_script'))
    
    # Save the script for viewing
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    script_filename = f"family_script_{timestamp}.txt"
    
    if not os.path.exists(COMIC_SCRIPTS_DIR):
        os.makedirs(COMIC_SCRIPTS_DIR)
    
    script_path = os.path.join(COMIC_SCRIPTS_DIR, script_filename)
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    return redirect(url_for('view_script', filename=script_filename))

# Original routes (keeping for backwards compatibility)
@app.route('/scripts')
def list_scripts():
    scripts = []
    if os.path.exists(COMIC_SCRIPTS_DIR):
        scripts = [f for f in os.listdir(COMIC_SCRIPTS_DIR) if f.endswith('.txt')]
        scripts.sort(reverse=True) # Show newest first
    return render_template('scripts_list.html', scripts=scripts)

@app.route('/script/<path:filename>')
def view_script(filename):
    filepath = os.path.join(COMIC_SCRIPTS_DIR, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            raw_content = f.read()
        script_content = parse_script_content(raw_content)
        
        hero_card_image_paths = []
        if script_content.get("ALL_CHARACTER_NAMES"):
            # Convert set to list to ensure order for processing, though order doesn't strictly matter here
            character_names_in_script = list(script_content["ALL_CHARACTER_NAMES"])
            
            # Attempt to load profiles for these characters to get their trading card images
            if os.path.exists(HERO_PROFILES_DIR):
                all_profile_files = [f for f in os.listdir(HERO_PROFILES_DIR) if f.endswith('.json')]
                loaded_profiles_for_script = {} # Store "ScriptName" -> profile_data

                for script_char_name_full in character_names_in_script:
                    # Normalize script character name: "HERO (DESCRIPTION)" -> "hero"
                    # Also handle names like "HERO:" from CHARACTERS section
                    processed_script_char_name = re.sub(r'\\(.*\\)', '', script_char_name_full).strip().lower()
                    
                    for profile_filename in all_profile_files:
                        # Derive hero name from filename: "Actual_Hero_Name.json" -> "actual hero name"
                        hero_name_from_file = profile_filename.replace(".json", "").replace("_", " ").lower()
                        
                        # Match if file hero name is in the script character name or vice-versa (flexible)
                        if hero_name_from_file in processed_script_char_name or processed_script_char_name in hero_name_from_file:
                            if script_char_name_full not in loaded_profiles_for_script: # Avoid reprocessing due to loose match
                                profile_path = os.path.join(HERO_PROFILES_DIR, profile_filename)
                                try:
                                    with open(profile_path, 'r', encoding='utf-8') as pf:
                                        hero_data = json.load(pf)
                                    image_path = hero_data.get("trading_card_image")
                                    if image_path:
                                        hero_card_image_paths.append(image_path)
                                    loaded_profiles_for_script[script_char_name_full] = hero_data # Mark as processed
                                    # Once a profile is matched for a script_char_name, break from inner loop
                                    # to avoid multiple cards if names are substrings of each other.
                                    # This prefers the first file that loosely matches.
                                    break 
                                except Exception as e:
                                    app.logger.error(f"Error loading profile {profile_filename} for script hero matching: {e}")
                                    
        return render_template('view_script.html', script_content=script_content, filename=filename, hero_card_images=list(set(hero_card_image_paths))) # Use set to ensure unique paths
    except FileNotFoundError:
        abort(404)
    except Exception as e:
        app.logger.error(f"Error processing script {filename}: {e}")
        abort(500)

@app.route('/profiles')
def list_profiles():
    profiles_data = []
    
    # Check if hero generation is in progress
    session_id = session.get('session_id')
    generation_in_progress = (session_id and 
                             session_id in generation_progress and 
                             generation_progress[session_id]['status'] == 'generating')
    
    # Load family-generated heroes from cache instead of session
    family_hash = session.get('family_hash')
    session_heroes = []
    if family_hash:
        session_heroes = load_heroes_from_cache(family_hash) or []
    
    # Store the full hero list in session temporarily for the view_family_hero route
    # This is just for the profiles page, not for create-conflict
    session['current_family_heroes'] = session_heroes
    
    for hero_index, hero in enumerate(session_heroes):
        profiles_data.append({
            "filename": None,  # Mark as session-based hero
            "hero_name": hero.get("hero_name", "Unknown Hero"),
            "trading_card_image": hero.get("trading_card_image"),
            "real_name": hero.get("real_name"),
            "age": hero.get("age"),
            "gender": hero.get("gender"),
            "description": hero.get("description"),
            "abilities": hero.get("abilities"),
            "catchphrase": hero.get("catchphrase"),
            "is_family_hero": True,
            "hero_index": hero_index  # Add the actual index for linking
        })
    
    # Only load static heroes if no family heroes exist (to avoid duplicates)
    if not session_heroes and os.path.exists(HERO_PROFILES_DIR):
        profile_files = [f for f in os.listdir(HERO_PROFILES_DIR) if f.endswith('.json')]
        profile_files.sort()
        for filename in profile_files:
            filepath = os.path.join(HERO_PROFILES_DIR, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    profiles_data.append({
                        "filename": filename,
                        "hero_name": data.get("hero_name", "Unknown Hero"),
                        "trading_card_image": data.get("trading_card_image"),
                        "real_name": data.get("real_name"),
                        "age": data.get("age"),
                        "gender": data.get("gender"),
                        "description": data.get("description"),
                        "abilities": data.get("abilities"),
                        "catchphrase": data.get("catchphrase"),
                        "is_family_hero": False
                    })
            except Exception as e:
                app.logger.error(f"Error loading profile {filename} for list view: {e}")
                profiles_data.append({
                    "filename": filename,
                    "hero_name": "Error Loading Profile",
                    "trading_card_image": None,
                    "is_family_hero": False
                })

    return render_template('profiles_list.html', profiles=profiles_data, generation_in_progress=generation_in_progress)

@app.route('/family-hero/<int:hero_index>')
def view_family_hero(hero_index):
    """View individual family hero details."""
    # Load from cache instead of session
    family_hash = session.get('family_hash')
    family_heroes = []
    if family_hash:
        family_heroes = load_heroes_from_cache(family_hash) or []
    
    # Fallback to current_family_heroes if available (from profiles page)
    if not family_heroes:
        family_heroes = session.get('current_family_heroes', [])
    
    if hero_index < 0 or hero_index >= len(family_heroes):
        abort(404)
    
    hero = family_heroes[hero_index]
    
    # If this is an AJAX request (for modal), return JSON
    if request.headers.get('Content-Type') == 'application/json' or request.args.get('format') == 'json':
        return jsonify(hero)
    
    # Otherwise return the full HTML page
    return render_template('view_family_hero.html', hero=hero, hero_index=hero_index)

@app.route('/profile/<path:filename>')
def view_profile(filename):
    filepath = os.path.join(HERO_PROFILES_DIR, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            profile_data = json.load(f)
        # For displaying the raw JSON prettily in HTML
        profile_json_str = json.dumps(profile_data, indent=4)
        return render_template('view_profile.html', profile=profile_data, profile_json_str=profile_json_str, filename=filename)
    except FileNotFoundError:
        abort(404)
    except json.JSONDecodeError:
        app.logger.error(f"Error decoding JSON for profile {filename}")
        abort(500) # Or show a specific error page
    except Exception as e:
        app.logger.error(f"Error processing profile {filename}: {e}")
        abort(500)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html', error=e), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html', error=e), 500

if __name__ == '__main__':
    # Create dummy errorhandler HTML files if they don't exist for completeness
    if not os.path.exists("templates/404.html"):
        with open("templates/404.html", "w") as f:
            f.write("<!DOCTYPE html><html><head><title>404 Not Found</title></head><body><h1>404 - Page Not Found</h1><p>Sorry, the page you are looking for does not exist.</p><p><a href=\"{{ url_for('list_scripts') }}\">Go to Home</a></p></body></html>")
    if not os.path.exists("templates/500.html"):
        with open("templates/500.html", "w") as f:
            f.write("<!DOCTYPE html><html><head><title>500 Internal Server Error</title></head><body><h1>500 - Internal Server Error</h1><p>Sorry, something went wrong on our end.</p><p><a href=\"{{ url_for('list_scripts') }}\">Go to Home</a></p></body></html>")
    app.run(debug=True, port=5001) 