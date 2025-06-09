#!/usr/bin/env python3
"""
Pytest configuration and fixtures for Family Superhero Adventure Creator tests
"""

import pytest
import tempfile
import os
import json
from unittest.mock import patch
import sys

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app
from app import create_family_hash, save_heroes_to_cache, load_heroes_from_cache

@pytest.fixture
def client():
    """Create test client with temporary directories"""
    # Create temporary directories for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        # Set up temporary directories
        app.HERO_PROFILES_DIR = os.path.join(temp_dir, "hero_profiles")
        app.COMIC_SCRIPTS_DIR = os.path.join(temp_dir, "comic_scripts")
        app.HERO_CACHE_DIR = os.path.join(temp_dir, "hero_cache")
        
        # Create directories
        os.makedirs(app.HERO_PROFILES_DIR, exist_ok=True)
        os.makedirs(app.COMIC_SCRIPTS_DIR, exist_ok=True)
        os.makedirs(app.HERO_CACHE_DIR, exist_ok=True)
        
        # Configure Flask for testing
        app.app.config['TESTING'] = True
        app.app.config['SECRET_KEY'] = 'test-secret-key'
        
        with app.app.test_client() as client:
            with app.app.app_context():
                yield client

@pytest.fixture
def sample_family():
    """Sample family member data for testing"""
    return [
        {
            'name': 'Alice',
            'age': '35',
            'gender': 'female',
            'hair_color': 'brown',
            'eye_color': 'blue',
            'favorite_colors': 'purple, silver',
            'glasses': False,
            'skills': 'coding, problem solving, teaching'
        },
        {
            'name': 'Bob',
            'age': '8',
            'gender': 'male',
            'hair_color': 'blonde',
            'eye_color': 'green',
            'favorite_colors': 'red, blue',
            'glasses': True,
            'skills': 'drawing, storytelling, imagination'
        }
    ]

@pytest.fixture
def sample_heroes():
    """Sample hero data for testing"""
    return [
        {
            'hero_name': 'Code Crusader',
            'real_name': 'Alice',
            'description': 'A brilliant programmer who fights bugs and viruses.',
            'abilities': ['Lightning-fast coding', 'Bug detection', 'System debugging'],
            'catchphrase': 'Time to debug the world!',
            'origin_story': 'When the digital world was under attack...',
            'trading_card_image': 'images/trading_cards/code_crusader_card.jpg',
            'age': '35',
            'gender': 'female',
            'hair_color': 'brown',
            'eye_color': 'blue',
            'glasses': False
        },
        {
            'hero_name': 'Captain Creativity',
            'real_name': 'Bob',
            'description': 'A young artist who brings drawings to life.',
            'abilities': ['Artistic creation', 'Story weaving', 'Imagination powers'],
            'catchphrase': 'Let your imagination soar!',
            'origin_story': 'With a magical paintbrush in hand...',
            'trading_card_image': 'images/trading_cards/captain_creativity_card.jpg',
            'age': '8',
            'gender': 'male',
            'hair_color': 'blonde',
            'eye_color': 'green',
            'glasses': True
        }
    ]

@pytest.fixture
def mock_openai():
    """Mock OpenAI API responses"""
    with patch('generate_hero_profiles.OpenAI') as mock_client:
        # Mock successful hero generation
        mock_response = {
            "heroes": [
                {
                    "hero_name": "Test Hero",
                    "real_name": "Test Person",
                    "description": "A test hero",
                    "abilities": ["Testing", "Validation"],
                    "catchphrase": "Test time!",
                    "origin_story": "Once upon a test..."
                }
            ]
        }
        
        mock_client.return_value.chat.completions.create.return_value.choices[0].message.content = json.dumps(mock_response)
        yield mock_client

@pytest.fixture
def session_with_data(client):
    """Test client with session data pre-populated"""
    with client.session_transaction() as sess:
        sess['family_members'] = [
            {
                'name': 'Test User',
                'age': '30',
                'gender': 'other',
                'hair_color': 'black',
                'eye_color': 'brown',
                'favorite_colors': 'green',
                'glasses': False,
                'skills': 'testing, validation'
            }
        ]
        sess['api_key'] = 'test-api-key'
        sess['session_id'] = 'test-session-123'
    return client 