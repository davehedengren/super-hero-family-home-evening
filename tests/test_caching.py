#!/usr/bin/env python3
"""
Unit tests for hero caching functionality
"""

import pytest
import json
import os
import tempfile
from unittest.mock import patch, mock_open
from app import create_family_hash, save_heroes_to_cache, load_heroes_from_cache


class TestHeroCaching:
    """Test hero caching functions"""
    
    def test_create_family_hash_identical_families(self, sample_family):
        """Test that identical families generate the same hash"""
        hash1 = create_family_hash(sample_family)
        hash2 = create_family_hash(sample_family)
        
        assert hash1 == hash2
        assert len(hash1) == 32  # MD5 hash length
        assert isinstance(hash1, str)
    
    def test_create_family_hash_different_families(self, sample_family):
        """Test that different families generate different hashes"""
        family1 = sample_family.copy()
        family2 = sample_family.copy()
        family2[0]['name'] = 'Different Name'
        
        hash1 = create_family_hash(family1)
        hash2 = create_family_hash(family2)
        
        assert hash1 != hash2
    
    def test_create_family_hash_order_independence(self):
        """Test that family member order doesn't affect hash"""
        family1 = [
            {'name': 'Alice', 'age': '35', 'skills': 'coding'},
            {'name': 'Bob', 'age': '8', 'skills': 'drawing'}
        ]
        family2 = [
            {'name': 'Bob', 'age': '8', 'skills': 'drawing'},
            {'name': 'Alice', 'age': '35', 'skills': 'coding'}
        ]
        
        hash1 = create_family_hash(family1)
        hash2 = create_family_hash(family2)
        
        assert hash1 == hash2
    
    def test_create_family_hash_glasses_difference(self, sample_family):
        """Test that glasses field affects hash"""
        family1 = sample_family.copy()
        family2 = sample_family.copy()
        family2[0]['glasses'] = True  # Change glasses for first member
        
        hash1 = create_family_hash(family1)
        hash2 = create_family_hash(family2)
        
        assert hash1 != hash2
    
    def test_save_heroes_to_cache_success(self, sample_heroes):
        """Test successful hero caching"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('app.HERO_CACHE_DIR', temp_dir):
                family_hash = "test_hash_123"
                save_heroes_to_cache(family_hash, sample_heroes)
                
                # Check that file was created
                cache_file = os.path.join(temp_dir, f"{family_hash}.json")
                assert os.path.exists(cache_file)
                
                # Check file contents
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)
                
                assert cached_data == sample_heroes
                assert len(cached_data) == 2
                assert cached_data[0]['hero_name'] == 'Code Crusader'
    
    def test_save_heroes_to_cache_creates_directory(self, sample_heroes):
        """Test that cache directory is created if it doesn't exist"""
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = os.path.join(temp_dir, "new_cache_dir")
            
            with patch('app.HERO_CACHE_DIR', cache_dir):
                family_hash = "test_hash_456"
                save_heroes_to_cache(family_hash, sample_heroes)
                
                # Check that directory was created
                assert os.path.exists(cache_dir)
                
                # Check that file was created
                cache_file = os.path.join(cache_dir, f"{family_hash}.json")
                assert os.path.exists(cache_file)
    
    def test_load_heroes_from_cache_success(self, sample_heroes):
        """Test successful hero loading from cache"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('app.HERO_CACHE_DIR', temp_dir):
                family_hash = "test_hash_789"
                
                # First save heroes to cache
                save_heroes_to_cache(family_hash, sample_heroes)
                
                # Then load them back
                loaded_heroes = load_heroes_from_cache(family_hash)
                
                assert loaded_heroes is not None
                assert loaded_heroes == sample_heroes
                assert len(loaded_heroes) == 2
                assert loaded_heroes[1]['hero_name'] == 'Captain Creativity'
    
    def test_load_heroes_from_cache_file_not_exists(self):
        """Test loading from cache when file doesn't exist"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('app.HERO_CACHE_DIR', temp_dir):
                family_hash = "nonexistent_hash"
                loaded_heroes = load_heroes_from_cache(family_hash)
                
                assert loaded_heroes is None
    
    def test_load_heroes_from_cache_invalid_json(self):
        """Test loading from cache with invalid JSON"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('app.HERO_CACHE_DIR', temp_dir):
                family_hash = "invalid_json_hash"
                cache_file = os.path.join(temp_dir, f"{family_hash}.json")
                
                # Create file with invalid JSON
                with open(cache_file, 'w') as f:
                    f.write("invalid json content")
                
                loaded_heroes = load_heroes_from_cache(family_hash)
                
                assert loaded_heroes is None
    
    def test_save_heroes_handles_exceptions(self, sample_heroes):
        """Test that save_heroes_to_cache handles exceptions gracefully"""
        with patch('builtins.open', mock_open()) as mock_file:
            mock_file.side_effect = PermissionError("Permission denied")
            
            # Should not raise exception
            save_heroes_to_cache("test_hash", sample_heroes)
            
            # Should have attempted to open file
            mock_file.assert_called_once()
    
    def test_family_hash_consistency_with_empty_fields(self):
        """Test hash consistency when some fields are empty"""
        family1 = [
            {'name': 'Alice', 'age': '', 'gender': 'female', 'hair_color': '', 
             'eye_color': '', 'favorite_colors': '', 'glasses': False, 'skills': 'coding'}
        ]
        family2 = [
            {'name': 'Alice', 'age': '', 'gender': 'female', 'hair_color': '', 
             'eye_color': '', 'favorite_colors': '', 'glasses': False, 'skills': 'coding'}
        ]
        
        hash1 = create_family_hash(family1)
        hash2 = create_family_hash(family2)
        
        assert hash1 == hash2
    
    def test_cache_integration_full_cycle(self, sample_family, sample_heroes):
        """Test full caching cycle: hash creation, save, and load"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('app.HERO_CACHE_DIR', temp_dir):
                # Create hash from family
                family_hash = create_family_hash(sample_family)
                
                # Save heroes
                save_heroes_to_cache(family_hash, sample_heroes)
                
                # Load heroes back
                loaded_heroes = load_heroes_from_cache(family_hash)
                
                # Verify full cycle worked
                assert loaded_heroes is not None
                assert loaded_heroes == sample_heroes
                assert len(loaded_heroes) == len(sample_heroes)
                
                # Verify hero details
                assert loaded_heroes[0]['real_name'] == sample_family[0]['name']
                assert loaded_heroes[1]['real_name'] == sample_family[1]['name'] 