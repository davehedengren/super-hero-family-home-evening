#!/usr/bin/env python3
"""
Unit tests for script parsing functionality
"""

import pytest
from app import parse_script_content, extract_character_name_from_line


class TestScriptParsing:
    """Test script content parsing functions"""
    
    def test_extract_character_name_simple(self):
        """Test extracting character name from simple dialogue line"""
        line = "CAPTAIN CALCULATOR: Time to crunch some numbers!"
        result = extract_character_name_from_line(line)
        assert result == "CAPTAIN CALCULATOR"
    
    def test_extract_character_name_with_spaces(self):
        """Test extracting character name with spaces"""
        line = "DR. PUNS-A-LOT: Ha! You're foiled!"
        result = extract_character_name_from_line(line)
        assert result == "DR. PUNS-A-LOT"
    
    def test_extract_character_name_no_colon(self):
        """Test extracting character name from line without colon"""
        line = "This is just a regular line"
        result = extract_character_name_from_line(line)
        assert result is None
    
    def test_extract_character_name_with_student_name(self):
        """Test extracting character name when student name is included"""
        line = "CAPTAIN CALCULATOR (Bob): My calculations say we need teamwork!"
        result = extract_character_name_from_line(line)
        assert result == "CAPTAIN CALCULATOR (Bob)"
    
    def test_parse_script_basic_structure(self):
        """Test parsing basic script structure"""
        script_content = """TITLE: The Great Cookie Caper

CHARACTERS:
CAPTAIN CALCULATOR: A brilliant mathematician superhero
DR. PUNS-A-LOT: A joke-telling hero who fights with wordplay

ROLE ASSIGNMENTS:
CAPTAIN CALCULATOR: Bob
DR. PUNS-A-LOT: Alice

SETTING: The Smith family kitchen, where a mysterious cookie thief has struck!

[SCENE START]
CAPTAIN CALCULATOR: My calculations indicate the cookies disappeared at exactly 3:14 PM!
DR. PUNS-A-LOT: That's a sweet mystery to solve!
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        assert parsed["TITLE"] == "The Great Cookie Caper"
        assert len(parsed["CHARACTERS_RAW"]) == 2
        assert "CAPTAIN CALCULATOR" in parsed["CHARACTERS_RAW"][0]
        assert len(parsed["ROLE_ASSIGNMENTS_LINES"]) == 2
        assert "The Smith family kitchen" in parsed["SETTING"]
        assert len(parsed["BODY_STRUCTURED"]) == 4  # Scene start, 2 dialogues, scene end
    
    def test_parse_script_dialogue_parsing(self):
        """Test parsing dialogue lines specifically"""
        script_content = """TITLE: Test Script

CHARACTERS:
HERO ONE: A test hero
HERO TWO: Another test hero

[SCENE START]
HERO ONE: This is a test line.
HERO TWO (Alice): This is another test line with student name.
(Both heroes look around suspiciously)
*The room fills with mysterious fog*
HERO ONE: What's happening?
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        # Check dialogue parsing
        dialogue_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "dialogue"]
        direction_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "direction"]
        
        assert len(dialogue_lines) == 3
        assert len(direction_lines) == 4  # Scene markers + 2 action lines
        
        # Check first dialogue
        assert dialogue_lines[0]["character"] == "HERO ONE"
        assert dialogue_lines[0]["text"] == "This is a test line."
        assert dialogue_lines[0]["student"] is None
        
        # Check dialogue with student name
        assert dialogue_lines[1]["character"] == "HERO TWO"
        assert dialogue_lines[1]["text"] == "This is another test line with student name."
        assert dialogue_lines[1]["student"] == "Alice"
    
    def test_parse_script_multiline_setting(self):
        """Test parsing multiline setting"""
        script_content = """TITLE: Test Script

SETTING: The Johnson family backyard on a sunny Saturday afternoon.
The heroes have gathered around the old oak tree where their secret hideout is hidden.

[SCENE START]
HERO: Let's start our adventure!
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        expected_setting = ("The Johnson family backyard on a sunny Saturday afternoon. "
                          "The heroes have gathered around the old oak tree where their secret hideout is hidden.")
        assert parsed["SETTING"] == expected_setting
    
    def test_parse_script_empty_sections(self):
        """Test parsing script with empty sections"""
        script_content = """TITLE: 

CHARACTERS:

SETTING: 

[SCENE START]
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        assert parsed["TITLE"] == ""
        assert len(parsed["CHARACTERS_RAW"]) == 0
        assert parsed["SETTING"] == ""
        assert len(parsed["BODY_STRUCTURED"]) == 2  # Just scene markers
    
    def test_parse_script_no_sections(self):
        """Test parsing script with minimal structure"""
        script_content = """Just some random text
without proper structure
HERO: But this should still be parsed as dialogue."""
        
        parsed = parse_script_content(script_content)
        
        # Should fall back to defaults for missing sections
        assert parsed["TITLE"] == "[TITLE NOT FOUND]"
        assert parsed["SETTING"] == "[SETTING NOT FOUND]"
        
        # Should still parse dialogue
        dialogue_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "dialogue"]
        assert len(dialogue_lines) == 1
        assert dialogue_lines[0]["character"] == "HERO"
    
    def test_parse_script_character_name_extraction(self):
        """Test that character names are properly extracted for matching"""
        script_content = """CHARACTERS:
CAPTAIN CALCULATOR: A math superhero
DR. WORD-WISE: A vocabulary hero
THE AMAZING ARTIST: A creative hero

[SCENE START]
CAPTAIN CALCULATOR: Hello there!
DR. WORD-WISE: Greetings!
THE AMAZING ARTIST: Hey everyone!
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        # Check that character names are extracted
        assert "CAPTAIN CALCULATOR" in parsed["ALL_CHARACTER_NAMES"]
        assert "DR. WORD-WISE" in parsed["ALL_CHARACTER_NAMES"]
        assert "THE AMAZING ARTIST" in parsed["ALL_CHARACTER_NAMES"]
        assert len(parsed["ALL_CHARACTER_NAMES"]) == 3
    
    def test_parse_script_direction_types(self):
        """Test parsing different types of stage directions"""
        script_content = """[SCENE START]
(The heroes enter the room cautiously)
*Lightning flashes outside*
HERO: What was that?
(They look at each other worriedly)
*Thunder rumbles in the distance*
Regular direction without special formatting
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        direction_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "direction"]
        
        # Should have scene markers and various direction types
        assert len(direction_lines) == 6
        
        # Check that different formats are preserved
        direction_texts = [item["text"] for item in direction_lines]
        assert any("(The heroes enter" in text for text in direction_texts)
        assert any("*Lightning flashes" in text for text in direction_texts)
        assert any("Regular direction" in text for text in direction_texts)
    
    def test_parse_script_role_assignments(self):
        """Test parsing role assignments section"""
        script_content = """ROLE ASSIGNMENTS:
CAPTAIN CALCULATOR: Bob Johnson
DR. WORD-WISE: Alice Smith
THE CREATIVE KID: Emma Davis

[SCENE START]
CAPTAIN CALCULATOR: Ready for action!
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        assert len(parsed["ROLE_ASSIGNMENTS_LINES"]) == 3
        assert "CAPTAIN CALCULATOR: Bob Johnson" in parsed["ROLE_ASSIGNMENTS_LINES"]
        assert "DR. WORD-WISE: Alice Smith" in parsed["ROLE_ASSIGNMENTS_LINES"]
        assert "THE CREATIVE_KID: Emma Davis" in parsed["ROLE_ASSIGNMENTS_LINES"]
    
    def test_parse_script_mixed_case_handling(self):
        """Test handling of mixed case in character names"""
        script_content = """[SCENE START]
Captain Calculator: This shouldn't be recognized as dialogue
CAPTAIN CALCULATOR: This should be recognized as dialogue
Note: This also shouldn't be dialogue
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        dialogue_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "dialogue"]
        direction_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "direction"]
        
        # Only the all-caps version should be recognized as dialogue
        assert len(dialogue_lines) == 1
        assert dialogue_lines[0]["character"] == "CAPTAIN CALCULATOR"
        
        # The others should be directions
        assert len(direction_lines) >= 3  # Including scene markers
    
    def test_parse_script_complex_real_world_example(self):
        """Test parsing a complex, realistic script"""
        script_content = """TITLE: The Case of the Missing Homework

CHARACTERS:
CAPTAIN CALCULATOR: A math-loving superhero with analytical powers
DR. WORD-WISE: A vocabulary expert who solves problems with language
THE CREATIVE KID: An artistic hero who thinks outside the box

ROLE ASSIGNMENTS:
CAPTAIN CALCULATOR: Dad
DR. WORD-WISE: Mom  
THE CREATIVE KID: Sarah

SETTING: The Thompson family living room on a school night. Books and papers are scattered everywhere, and there's a sense of urgency in the air.

[SCENE START]
(The three heroes stand in the center of the room, looking determined)
CAPTAIN CALCULATOR: According to my calculations, Sarah's homework was last seen at exactly 7:30 PM!
DR. WORD-WISE: The evidence suggests we need to search systematically. Let's examine the clues!
THE CREATIVE KID (Sarah): Wait! I remember now - I was working on my art project and...
(She pauses dramatically)
THE CREATIVE KID: I might have accidentally mixed my homework in with my drawings!
*Everyone rushes to the art supplies*
CAPTAIN CALCULATOR: My mathematical mind says to check the folders alphabetically!
DR. WORD-WISE: And my vocabulary tells me to look for anything labeled "assignment" or "homework"!
(They search through papers together)
THE CREATIVE KID: Found it! It was hiding between my superhero sketches!
CAPTAIN CALCULATOR: Another case solved through teamwork!
DR. WORD-WISE: Indeed! The power of family cooperation prevails again!
(All three heroes high-five)
[SCENE END]"""
        
        parsed = parse_script_content(script_content)
        
        # Verify all sections parsed correctly
        assert parsed["TITLE"] == "The Case of the Missing Homework"
        assert len(parsed["CHARACTERS_RAW"]) == 3
        assert len(parsed["ROLE_ASSIGNMENTS_LINES"]) == 3
        assert "Thompson family living room" in parsed["SETTING"]
        
        # Count different types of content
        dialogue_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "dialogue"]
        direction_lines = [item for item in parsed["BODY_STRUCTURED"] if item["type"] == "direction"]
        
        assert len(dialogue_lines) == 8  # All the spoken lines
        assert len(direction_lines) >= 6  # Scene markers plus action lines
        
        # Verify character names are properly extracted
        assert "CAPTAIN CALCULATOR" in parsed["ALL_CHARACTER_NAMES"]
        assert "DR. WORD-WISE" in parsed["ALL_CHARACTER_NAMES"]
        assert "THE CREATIVE KID" in parsed["ALL_CHARACTER_NAMES"]
        
        # Verify student name parsing in dialogue
        creative_kid_lines = [line for line in dialogue_lines if line["character"] == "THE CREATIVE KID"]
        assert len(creative_kid_lines) == 3
        assert creative_kid_lines[0]["student"] == "Sarah"
        assert creative_kid_lines[1]["student"] is None  # No student name in second line
        assert creative_kid_lines[2]["student"] is None  # No student name in third line 