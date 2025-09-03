# SkillScape - RuneScape-Style Skill Tracker

A personal skill tracking application with a RuneScape-inspired interface design.

## Features

- **RuneScape-Style Interface**: Dark medieval theme with gold accents
- **Skill Panel**: Right-side panel showing all skills with their current levels
- **Progress Tracking**: Track XP and level progress for various life skills
- **Skill Grades**: Master, Elite, Expert, Competent, and Rookie grades
- **Progress Logs**: Detailed history of all skill activities
- **Responsive Design**: Works on desktop and mobile devices

## Skills Included

- **Reading**: Track pages read
- **Studying**: Track study hours
- **Workout**: Track workout sessions
- **Cardio**: Track cardio hours
- **Leetcode**: Track coding problems solved
- **Flexibility**: Track stretching minutes
- **No Sugar**: Track days without sugar
- **Read Paper**: Track academic papers read
- **Calisthenics**: Track various exercises (pushups, situps, squats, pullups, planks)

## How to Use

1. **Start the Application**:
   ```bash
   python app.py
   ```

2. **Access the Interface**:
   - Open your browser and go to `http://localhost:5000`
   - You'll see the RuneScape-style interface with a skill panel on the right

3. **Log Progress**:
   - Click on any skill card in the main area
   - Enter the amount of units completed
   - Click "Log [Unit]" to record your progress

4. **View Skill Details**:
   - Click on any skill in the right panel or main area
   - See detailed progress, logs, and statistics

5. **Add New Skills**:
   - Click "Add Skill" button
   - Enter the skill name
   - The skill will be added to your tracking system

## Interface Design

The application features a RuneScape-inspired design with:

- **Dark Medieval Theme**: Brown and gold color scheme
- **Medieval Font**: Uses MedievalSharp font for authentic feel
- **Skill Panel**: Right-side panel showing all skills in a grid layout
- **Progress Bars**: Animated progress bars with RuneScape-style colors
- **Hover Effects**: Interactive elements with hover animations
- **Responsive Layout**: Adapts to different screen sizes

## Technical Details

- **Backend**: Flask (Python)
- **Database**: SQLite
- **Frontend**: HTML, CSS, JavaScript
- **Styling**: Custom RuneScape-inspired CSS with CSS variables
- **Icons**: Emoji-based skill icons for easy recognition

## XP System

The application uses a custom XP curve similar to RuneScape:
- Each skill has its own XP requirements per level
- Skills have different units (pages, hours, exercises, etc.)
- XP is calculated based on units completed
- Levels range from 1 to 99 (Master level)

## Grade System

- **Master** (99): Gold color
- **Elite** (85-98): Orange color  
- **Expert** (75-84): Purple color
- **Competent** (50-74): Blue color
- **Rookie** (1-49): Brown color

## Special Features

- **Calisthenics**: Multiple exercise types with different XP values
- **No Sugar**: Includes relapse functionality for tracking setbacks
- **Progress Logs**: Detailed history with timestamps
- **Delete Functionality**: Remove skills or individual log entries

## Running the Application

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   python app.py
   ```

3. Open your browser to `http://localhost:5000`

The application will automatically create the database and add default skills on first run. 