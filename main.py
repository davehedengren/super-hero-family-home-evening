#!/usr/bin/env python3
"""
Family Superhero Adventure Creator
Main entry point for Replit
"""

from app import app

if __name__ == '__main__':
    # Replit expects the app to run on 0.0.0.0 and port 5000, but locally we'll use 5001
    app.run(host='0.0.0.0', port=5001, debug=True) 