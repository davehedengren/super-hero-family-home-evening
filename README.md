# Family Superhero Adventure Creator 🦸‍♀️🦸‍♂️

Transform your family's unique strengths and talents into amazing superheroes, then create custom comic scripts you can act out together!

## ✨ What Makes This Special

This interactive web application uses AI to create personalized superhero adventures for families. Whether your kid is great at math, loves to tell jokes, or has an incredible imagination - we'll turn those strengths into superpowers!

### 🎯 Perfect For:
- **Families** looking for creative bonding activities
- **Classrooms** wanting engaging, educational fun
- **Youth Groups** needing interactive teamwork exercises
- **Anyone** who wants to see their talents as superpowers!

## 🚀 Features

### 🌟 Interactive Family Input
- **Detailed Character Creation**: Add individual family members with:
  - Name, age, and gender
  - Physical appearance (hair color, eye color, favorite colors)
  - Skills, talents, and unique abilities
- **Dynamic Form Management**: Easily add or remove family members
- **Secure API Key Input**: Users provide their own OpenAI API key for privacy

### 🎨 AI-Powered Hero Generation
- **Parallel Processing**: Heroes generate simultaneously for faster results
- **Real-time Updates**: See heroes appear as they complete generation
- **Personalized Superheroes**: Each family member gets a unique hero identity
- **Custom Trading Cards**: Beautiful vintage-style hero portraits
- **Real Identity Integration**: Heroes maintain connection to real family members
- **Detailed Backstories**: Rich character development based on real strengths
- **Hero Gallery Exploration**: Browse existing heroes while yours generate
- **Smart Caching System**: Heroes are automatically saved and reused for identical family configurations
- **Interactive Hero Cards**: Click any hero card to view detailed information in a popup
- **Enhanced Visual Design**: Larger, more beautiful hero cards with golden hover effects

### 🎭 Interactive Script Creation
- **Hero Selection**: Choose which heroes to include in your adventure
- **Custom Conflicts**: Add your own challenges or let AI surprise you
- **Family-Friendly Scripts**: 3-5 minute adventures perfect for acting out
- **Role Integration**: Scripts include real names alongside hero identities

### 🖥️ Beautiful Web Interface
- **Modern, Mobile-Friendly Design**: Works great on all devices
- **Loading Animations**: Engaging progress indicators during AI generation
- **Easy Navigation**: Intuitive flow from creation to performance
- **Visual Hero Cards**: Interactive selection with hero portraits

## 🛠️ Getting Started

### Local Development

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd super-hero-mashup-scripts
   ```

2. **Set up virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

5. **Open your browser:**
   Navigate to `http://127.0.0.1:5001`

### Replit Deployment

This app is ready for Replit! Simply:

1. **Import to Replit**: Upload files or import from GitHub
2. **Set API Key**: Users will enter their own OpenAI API key during use
3. **Run**: Replit automatically detects `main.py` and starts the app
4. **Share**: Give families the Replit URL to create their own adventures!

## 🎪 How Families Use It

### Step 1: Family Details
- Enter each family member's information
- Describe their unique talents and strengths
- Add physical details for more personalized heroes

### Step 2: Hero Generation
- Watch the loading animation as AI creates heroes
- See beautiful trading card portraits
- Review each hero's unique abilities and backstory

### Step 3: Adventure Selection
- Choose which heroes to include
- Optionally add a specific conflict or challenge
- Generate a custom family script

### Step 4: Performance Time!
- Read the generated script together
- Assign roles to family members
- Act out your superhero adventure!

## 🎨 Technical Features

### AI Integration
- **OpenAI GPT Models**: Latest language models for creative content
- **DALL-E Image Generation**: Custom hero portraits and trading cards
- **Jinja2 Templating**: Flexible prompt engineering
- **JSON Response Parsing**: Robust data handling

### Web Application
- **Flask Framework**: Lightweight, fast web server
- **Session Management**: Secure user data handling
- **Progressive Enhancement**: Works with or without JavaScript
- **Responsive Design**: Beautiful on desktop and mobile

### Performance & Caching
- **MD5-Based Hero Caching**: Intelligent reuse of generated heroes
- **Hash-Based Family Fingerprinting**: Secure family configuration identification
- **Automatic Cache Management**: Seamless background caching with error handling
- **Instant Loading**: Cached heroes load immediately on repeat visits

### Security & Privacy
- **User-Provided API Keys**: No server-side API key storage
- **Session-Based Data**: Information cleared after use
- **Local Processing**: All family data stays secure
- **Cache Isolation**: Each family configuration securely cached separately

## 📁 Project Structure

```
super-hero-mashup-scripts/
├── main.py                    # Replit entry point
├── app.py                     # Flask web application
├── generate_hero_profiles.py  # Hero creation logic
├── generate_comic_script.py   # Script generation logic
├── generate_trading_card.py   # Image generation logic
├── templates/                 # HTML templates
│   ├── home.html             # Landing page
│   ├── enter_strengths.html  # Family input form
│   ├── select_heroes.html    # Hero selection
│   └── view_script.html      # Script display
├── static/                   # Static assets
│   └── images/              # Generated hero images
├── hero_profiles/           # Generated hero data
├── hero_cache/              # Cached hero configurations
├── comic_scripts/           # Generated scripts
├── tests/                   # Unit and integration tests
└── requirements.txt         # Python dependencies
```

## 🎯 Educational Value

### For Families:
- **Celebrating Strengths**: Highlights each person's unique gifts
- **Creative Collaboration**: Working together to create and perform
- **Confidence Building**: Seeing yourself as a superhero!
- **Communication Skills**: Reading and acting out scripts

### For Educators:
- **Team Building**: Collaborative creation and performance
- **Creative Writing**: Example of story structure and character development
- **Technology Integration**: AI tools for educational purposes
- **Public Speaking**: Practice through performance

## 🚀 Future Ideas

- **Voice Acting**: Record family performances
- **Multiple Adventures**: Generate ongoing series with same heroes
- **Hero Evolution**: Characters grow and develop new powers
- **Community Sharing**: Safe sharing of family adventures
- **Multiple Languages**: International family support

## 🧪 Testing

This project includes comprehensive unit and integration tests to ensure reliability:

### Running Tests

```bash
# Install test dependencies
pip install -r test_requirements.txt

# Run all tests
python run_tests.py

# Run tests with coverage report
python run_tests.py --coverage

# Run tests with verbose output
python run_tests.py --verbose

# Run tests with code quality checks
python run_tests.py --lint
```

### Test Coverage

The test suite covers:
- **Hero caching functionality**: Hash generation, cache save/load, error handling
- **Web route integration**: All Flask routes and form processing  
- **Script parsing**: Complex script structure parsing and validation
- **Session management**: User data handling and security
- **Error scenarios**: Graceful handling of edge cases

### Adding New Tests

When adding features:
1. **Unit tests**: Add to appropriate `tests/test_*.py` file
2. **Integration tests**: Update `tests/test_web_routes.py` 
3. **Run test suite**: Use `python run_tests.py --coverage` to verify

## 🤝 Contributing

We welcome contributions! Whether you're fixing bugs, adding features, or improving documentation, your help makes this project better for families everywhere.

### Before Submitting Changes
1. **Run the test suite**: `python run_tests.py --coverage`
2. **Verify all tests pass**: Ensure no regressions
3. **Add tests for new features**: Maintain test coverage
4. **Update documentation**: Keep README current

## 📜 License

This project is designed to bring families together through creative storytelling and should be used in the spirit of fun, learning, and connection.

---

**Ready to discover your family's superpowers?** 🌟

Get started at your Replit deployment or run locally and visit `http://127.0.0.1:5001`! 