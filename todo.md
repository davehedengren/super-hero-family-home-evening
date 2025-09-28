# Project TODO List

- [ ] **Setup & Configuration**
    - [x] Create `README.md` (updated for two-stage process)
    - [x] Create `todo.md` (updated for two-stage process)
    - [x] Create Python virtual environment
    - [x] Confirm `OPENAI_API_KEY` is in `.env`
    - [x] Create `hero_profiles/` directory
- [ ] **Input Processing (Gifts Data)**
    - [x] Define a way to read the input file (local CSV: `Gifts (Responses) - Form Responses 1.csv`)
    - [x] Create sample CSV input file (`Gifts (Responses) - Form Responses 1.csv`)
    - [ ] Write script to concatenate all gift descriptions from the CSV file into a single text block (`process_gifts.py` - done, may need minor adjustments if output format for LLM changes)

- [ ] **Stage 1: Superhero Profile Generation**
    - [x] Develop Jinja template for LLM prompt (Superhero Profile Generation) (`prompt_hero_generation.jinja2`)
    - [x] Write script to interact with OpenAI API (o3 model) for profile generation (`generate_hero_profiles.py`):
        - [x] Send concatenated gifts and profile generation prompt to LLM.
        - [x] Receive and parse LLM response (e.g., 3 superhero profiles).
    - [x] Define format for superhero profiles (e.g., JSON, structured text) -> Chosen: JSON, one file per hero.
    - [x] Write script to save generated superhero profiles to `hero_profiles/` directory (`generate_hero_profiles.py`).

- [ ] **Stage 2: Comic Script Generation**
    - [x] Write script to load/sample superhero profiles from `hero_profiles/` directory (`generate_comic_script.py`).
    - [x] Develop Jinja template for LLM prompt (Comic Script Generation) (`prompt_comic_generation.jinja2`).
    - [x] Write script to interact with OpenAI API (o3 model) for script generation (`generate_comic_script.py`):
        - [x] Send selected hero profiles and script generation prompt to LLM.
        - [x] Receive and parse LLM response (comic play script).
    - [x] Define format for the output comic play script -> Chosen: Text-based (Title, Characters, Setting, Dialogue, Stage Directions).
    - [x] Write script to save or display the generated comic script (`generate_comic_script.py`, saves to `comic_scripts/` dir).

- [ ] **Refinement & Testing**
    - [ ] Test Stage 1 with various inputs of gifts and abilities.
    - [ ] Test Stage 2 with various combinations of hero profiles.
    - [ ] Refine prompts for both stages (humor, cheesiness, teamwork, character consistency).
    - [ ] Ensure content is appropriate for the target audience

- [ ] **Web Interface (Local)**
    - [x] Choose a Python web framework (e.g., Flask, FastAPI) -> Chosen: Flask
    - [x] Add chosen web framework to `requirements.txt` and install.
    - [x] Create `templates/` directory for HTML files.
    - [x] Design and create HTML template for listing available comic scripts (`scripts_list.html`).
    - [x] Design and create HTML template for displaying a single comic script (`view_script.html`):
        - [x] Display title, characters, setting, and script body.
        - [x] Include basic UI for suggesting/assigning roles (e.g., input field next to character names).
    - [x] Design and create HTML template for listing available hero profiles (`profiles_list.html`).
    - [x] Design and create HTML template for displaying a single hero profile (`view_profile.html`).
    - [x] Write main web application script (e.g., `app.py`):
        - [x] Route to serve static files (if any, e.g., CSS) - (Basic CSS in templates, static dir not yet used).
        - [x] Route to list comic scripts (reading from `comic_scripts/` directory).
        - [x] Route to display a single comic script.
        - [x] Route to list hero profiles (reading from `hero_profiles/` directory).
        - [x] Route to display a single hero profile.
        - [ ] (Optional/Future) Logic to handle role assignment submissions.
    - [ ] Add basic CSS for readability and usability - (Initial CSS added directly in HTML templates).
    - [x] Update `README.md` with instructions on how to run the web interface.

# TODO: Testing & Quality Assurance

## ✅ Completed Tasks

- [x] Create comprehensive test suite structure
- [x] Implement hero caching unit tests
- [x] Add web route integration tests  
- [x] Create script parsing validation tests
- [x] Set up test fixtures and mock data
- [x] Add test runner with coverage reporting
- [x] Update README with testing documentation
- [x] Create test requirements file

## 🔲 Additional Testing Tasks

### Unit Tests
- [ ] Add tests for `generate_hero_profiles.py` functions
- [ ] Create tests for `generate_comic_script.py` logic
- [ ] Add tests for `generate_trading_card.py` image generation
- [ ] Test error handling in AI API calls
- [ ] Add tests for prompt template rendering

### Integration Tests  
- [ ] Test full hero generation workflow end-to-end
- [ ] Add tests for script generation with real hero data
- [ ] Test image generation pipeline with mocked OpenAI
- [ ] Add tests for session persistence across requests
- [ ] Test concurrent user sessions

### Performance Tests
- [ ] Add load testing for hero generation
- [ ] Test caching performance with large datasets
- [ ] Benchmark script parsing with complex scripts
- [ ] Test memory usage during parallel hero creation

### Security Tests
- [ ] Test API key handling and validation
- [ ] Add tests for input sanitization
- [ ] Test session security and isolation
- [ ] Validate file upload restrictions
- [ ] Test cache file permissions

### UI/Frontend Tests
- [ ] Add Selenium tests for complete user workflows
- [ ] Test responsive design on different screen sizes
- [ ] Add accessibility testing with screen readers
- [ ] Test JavaScript functionality across browsers
- [ ] Validate form validation and error messages

### Edge Cases
- [ ] Test with extremely long family member names
- [ ] Add tests for special characters in input
- [ ] Test behavior with network timeouts
- [ ] Add tests for disk space limitations
- [ ] Test with corrupted cache files

## 🎯 Quality Assurance Tasks

### Code Quality
- [ ] Set up automated code formatting with Black
- [ ] Add type hints throughout codebase
- [ ] Set up pre-commit hooks for testing
- [ ] Add docstring validation
- [ ] Implement code complexity analysis

### Documentation
- [ ] Add API documentation for all functions
- [ ] Create troubleshooting guide
- [ ] Document deployment procedures
- [ ] Add architecture diagrams
- [ ] Create user manual with screenshots

### Monitoring & Logging
- [ ] Add structured logging throughout application
- [ ] Set up error monitoring and alerting
- [ ] Add performance monitoring
- [ ] Create health check endpoints
- [ ] Add metrics collection for usage analytics

## 🚀 Future Enhancement Tests

### New Features
- [ ] Add tests for multiple language support
- [ ] Test hero evolution/progression system
- [ ] Add tests for community sharing features
- [ ] Test voice recording functionality
- [ ] Add tests for hero team formation

### Scalability
- [ ] Test Redis-based session storage
- [ ] Add tests for database integration
- [ ] Test CDN integration for images
- [ ] Add tests for horizontal scaling
- [ ] Test queue-based hero generation

## 📋 Testing Checklist for Future Changes

When making changes to the codebase:

- [ ] Write tests before implementing features (TDD)
- [ ] Ensure all existing tests continue to pass
- [ ] Add integration tests for new web routes
- [ ] Test error scenarios and edge cases
- [ ] Update test fixtures if data structures change
- [ ] Run full test suite with coverage reporting
- [ ] Update documentation for new features
- [ ] Test in multiple environments (dev, staging)
- [ ] Validate performance impact of changes
- [ ] Review test coverage and add missing tests 