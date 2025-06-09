#!/usr/bin/env python3
"""
Integration tests for web application routes
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from app import generation_progress


class TestWebRoutes:
    """Test Flask web application routes"""
    
    def test_home_page(self, client):
        """Test home page loads correctly"""
        response = client.get('/')
        
        assert response.status_code == 200
        assert b'Family Superhero Adventure Creator' in response.data
        assert b'Start Your Adventure' in response.data or b'Enter Family Details' in response.data
    
    def test_enter_strengths_page(self, client):
        """Test family input page loads correctly"""
        response = client.get('/enter-strengths')
        
        assert response.status_code == 200
        assert b'Family Details' in response.data or b'Enter Family' in response.data
        assert b'name' in response.data  # Form should have name inputs
        assert b'skills' in response.data  # Form should have skills inputs
    
    def test_generate_heroes_missing_api_key(self, client):
        """Test hero generation without API key"""
        response = client.post('/generate-heroes', data={
            'members[0][name]': 'Test User',
            'members[0][age]': '30',
            'members[0][gender]': 'other',
            'members[0][skills]': 'testing'
        })
        
        assert response.status_code == 302  # Redirect
        # Should redirect back to enter-strengths with error
    
    def test_generate_heroes_missing_family_data(self, client):
        """Test hero generation without family member data"""
        response = client.post('/generate-heroes', data={
            'api_key': 'test-key'
        })
        
        assert response.status_code == 302  # Redirect
        # Should redirect back to enter-strengths with error
    
    def test_generate_heroes_with_valid_data(self, client):
        """Test hero generation with valid data"""
        with patch('app.threading.Thread') as mock_thread:
            response = client.post('/generate-heroes', data={
                'api_key': 'test-api-key',
                'members[0][name]': 'Alice',
                'members[0][age]': '35',
                'members[0][gender]': 'female',
                'members[0][hair_color]': 'brown',
                'members[0][eye_color]': 'blue',
                'members[0][favorite_colors]': 'purple',
                'members[0][glasses]': 'false',
                'members[0][skills]': 'coding, teaching'
            })
            
            assert response.status_code == 302  # Redirect to hero-generation
            mock_thread.assert_called_once()  # Background thread should start
    
    def test_generate_heroes_with_cached_heroes(self, client, sample_family, sample_heroes):
        """Test hero generation uses cached heroes when available"""
        with patch('app.load_heroes_from_cache', return_value=sample_heroes):
            response = client.post('/generate-heroes', data={
                'api_key': 'test-api-key',
                'members[0][name]': 'Alice',
                'members[0][age]': '35',
                'members[0][gender]': 'female',
                'members[0][skills]': 'coding'
            })
            
            assert response.status_code == 302  # Redirect
            
            # Check session has cached heroes
            with client.session_transaction() as sess:
                assert 'generated_heroes' in sess
                assert len(sess['generated_heroes']) == 2
    
    def test_hero_generation_page_no_data(self, client):
        """Test hero generation page without family data"""
        response = client.get('/hero-generation')
        
        assert response.status_code == 302  # Should redirect to enter-strengths
    
    def test_hero_generation_page_with_data(self, session_with_data):
        """Test hero generation page with family data in session"""
        response = session_with_data.get('/hero-generation')
        
        assert response.status_code == 200
        assert b'Hero Generation' in response.data or b'Generating' in response.data
    
    def test_hero_generation_status_no_session(self, client):
        """Test hero generation status without session"""
        response = client.get('/hero-generation-status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'not_found'
    
    def test_hero_generation_status_with_progress(self, client):
        """Test hero generation status with active generation"""
        # Set up progress tracking
        session_id = 'test-session-123'
        generation_progress[session_id] = {
            'status': 'generating',
            'total_heroes': 2,
            'completed_heroes': [],
            'current_step': 'Analyzing family strengths...'
        }
        
        with client.session_transaction() as sess:
            sess['session_id'] = session_id
        
        response = client.get('/hero-generation-status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'generating'
        assert data['total_heroes'] == 2
        assert data['current_step'] == 'Analyzing family strengths...'
        
        # Clean up
        del generation_progress[session_id]
    
    def test_hero_generation_status_completed(self, client, sample_heroes):
        """Test hero generation status when completed"""
        session_id = 'test-session-456'
        generation_progress[session_id] = {
            'status': 'completed',
            'completed_heroes': sample_heroes,
            'current_step': 'Generation complete!'
        }
        
        with client.session_transaction() as sess:
            sess['session_id'] = session_id
        
        response = client.get('/hero-generation-status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'completed'
        assert len(data['completed_heroes']) == 2
        
        # Check that heroes are stored in session
        with client.session_transaction() as sess:
            assert 'generated_heroes' in sess
            assert len(sess['generated_heroes']) == 2
        
        # Clean up
        del generation_progress[session_id]
    
    def test_create_conflict_no_heroes(self, client):
        """Test conflict creation page without heroes"""
        response = client.get('/create-conflict')
        
        assert response.status_code == 302  # Should redirect
    
    def test_create_conflict_with_heroes(self, client, sample_heroes):
        """Test conflict creation page with heroes in session"""
        with client.session_transaction() as sess:
            sess['generated_heroes'] = sample_heroes
        
        response = client.get('/create-conflict')
        
        assert response.status_code == 200
        assert b'Create Your Adventure' in response.data or b'conflict' in response.data.lower()
        # Should show hero cards
        assert sample_heroes[0]['hero_name'].encode() in response.data
    
    def test_view_family_hero_valid_index(self, client, sample_heroes):
        """Test viewing individual hero details"""
        with client.session_transaction() as sess:
            sess['generated_heroes'] = sample_heroes
        
        response = client.get('/family-hero/0')
        
        assert response.status_code == 200
        assert sample_heroes[0]['hero_name'].encode() in response.data
        assert sample_heroes[0]['description'].encode() in response.data
    
    def test_view_family_hero_invalid_index(self, client, sample_heroes):
        """Test viewing hero with invalid index"""
        with client.session_transaction() as sess:
            sess['generated_heroes'] = sample_heroes
        
        response = client.get('/family-hero/99')
        
        assert response.status_code == 404
    
    def test_view_family_hero_no_heroes(self, client):
        """Test viewing hero without heroes in session"""
        response = client.get('/family-hero/0')
        
        assert response.status_code == 302  # Should redirect
    
    def test_form_data_parsing_with_glasses(self, client):
        """Test that glasses checkbox is parsed correctly"""
        with patch('app.threading.Thread'):
            # Test with glasses checked
            response = client.post('/generate-heroes', data={
                'api_key': 'test-api-key',
                'members[0][name]': 'Alice',
                'members[0][age]': '35',
                'members[0][gender]': 'female',
                'members[0][skills]': 'coding',
                'members[0][glasses]': 'true'
            })
            
            # Check session data
            with client.session_transaction() as sess:
                family_members = sess.get('family_members', [])
                assert len(family_members) == 1
                assert family_members[0]['glasses'] is True
    
    def test_form_data_parsing_without_glasses(self, client):
        """Test that unchecked glasses field is handled correctly"""
        with patch('app.threading.Thread'):
            # Test without glasses field (unchecked checkbox)
            response = client.post('/generate-heroes', data={
                'api_key': 'test-api-key',
                'members[0][name]': 'Bob',
                'members[0][age]': '8',
                'members[0][gender]': 'male',
                'members[0][skills]': 'drawing'
                # No glasses field = unchecked
            })
            
            # Check session data
            with client.session_transaction() as sess:
                family_members = sess.get('family_members', [])
                assert len(family_members) == 1
                assert family_members[0]['glasses'] is False
    
    def test_multiple_family_members_parsing(self, client):
        """Test parsing multiple family members from form"""
        with patch('app.threading.Thread'):
            response = client.post('/generate-heroes', data={
                'api_key': 'test-api-key',
                'members[0][name]': 'Alice',
                'members[0][age]': '35',
                'members[0][gender]': 'female',
                'members[0][skills]': 'coding',
                'members[1][name]': 'Bob',
                'members[1][age]': '8',
                'members[1][gender]': 'male',
                'members[1][skills]': 'drawing',
                'members[1][glasses]': 'true'
            })
            
            # Check session data
            with client.session_transaction() as sess:
                family_members = sess.get('family_members', [])
                assert len(family_members) == 2
                assert family_members[0]['name'] == 'Alice'
                assert family_members[0]['glasses'] is False
                assert family_members[1]['name'] == 'Bob'
                assert family_members[1]['glasses'] is True
    
    def test_404_error_handler(self, client):
        """Test 404 error handler"""
        response = client.get('/nonexistent-page')
        
        assert response.status_code == 404
        assert b'404' in response.data or b'Not Found' in response.data
    
    def test_session_management(self, client):
        """Test that sessions work correctly"""
        with client.session_transaction() as sess:
            sess['test_key'] = 'test_value'
        
        # Make a request and check session persists
        response = client.get('/')
        assert response.status_code == 200
        
        with client.session_transaction() as sess:
            assert sess.get('test_key') == 'test_value' 