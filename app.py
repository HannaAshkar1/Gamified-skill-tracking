from flask import Flask, render_template, g, request, redirect, url_for
import sqlite3
import os
import math
import base64

app = Flask(__name__)
DATABASE = 'database.db'

# XP curve: RuneScape style (approximate)
def xp_for_level(level):
    xp = 0
    for i in range(1, level):
        xp += math.floor(i + 300 * 2 ** (i / 7.0))
    return math.floor(xp / 4)

def level_for_xp(xp):
    for level in range(1, 100):
        if xp < xp_for_level(level + 1):
            return level
    return 99

# XP curve: RuneScape style (approximate), with per-skill logic

def xp_for_level_reading(level):
    if level == 1:
        return 0
    a = 3
    r = 1.06
    xp = 0
    for i in range(1, level):
        xp += int(a * (r ** (i - 1)))
    return xp

def level_for_xp_reading(xp):
    for level in range(1, 100):
        if xp < xp_for_level_reading(level + 1):
            return level
    return 99

# Skill icons (simple SVG representations)
SKILL_ICONS = {
    'Reading': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="4" y="6" width="24" height="20" rx="2" stroke="#ffd700" stroke-width="2" fill="none"/><line x1="8" y1="12" x2="24" y2="12" stroke="#ffd700" stroke-width="2"/><line x1="8" y1="16" x2="20" y2="16" stroke="#ffd700" stroke-width="2"/><line x1="8" y1="20" x2="16" y2="20" stroke="#ffd700" stroke-width="2"/></svg>',
    'Studying': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="16" cy="16" r="12" stroke="#4169e1" stroke-width="2" fill="none"/><path d="M12 16l3 3 5-5" stroke="#4169e1" stroke-width="2" fill="none"/></svg>',
    'Workout': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="16" cy="12" r="4" stroke="#32cd32" stroke-width="2" fill="none"/><path d="M8 24c0-4 3-8 8-8s8 4 8 8" stroke="#32cd32" stroke-width="2" fill="none"/></svg>',
    'Cardio': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M6 16c0-5 4-10 10-10s10 5 10 10" stroke="#dc143c" stroke-width="2" fill="none"/><path d="M8 20l4-4 4 4 4-4 4 4" stroke="#dc143c" stroke-width="2" fill="none"/></svg>',
    'Leetcode': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="4" y="4" width="24" height="24" rx="2" stroke="#ff8c00" stroke-width="2" fill="none"/><text x="16" y="20" text-anchor="middle" fill="#ff8c00" font-size="12" font-family="Arial">LC</text></svg>',
    'Flexibility': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M8 8c0-4 4-8 8-8s8 4 8 8" stroke="#9370db" stroke-width="2" fill="none"/><path d="M8 24c0-4 4-8 8-8s8 4 8 8" stroke="#9370db" stroke-width="2" fill="none"/></svg>',
    'No Sugar': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="16" cy="16" r="12" stroke="#ffd700" stroke-width="2" fill="none"/><line x1="8" y1="8" x2="24" y2="24" stroke="#ffd700" stroke-width="2"/><line x1="24" y1="8" x2="8" y2="24" stroke="#ffd700" stroke-width="2"/></svg>',
    'Read Paper': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="6" y="4" width="20" height="24" rx="1" stroke="#4169e1" stroke-width="2" fill="none"/><line x1="10" y1="10" x2="22" y2="10" stroke="#4169e1" stroke-width="2"/><line x1="10" y1="14" x2="22" y2="14" stroke="#4169e1" stroke-width="2"/><line x1="10" y1="18" x2="18" y2="18" stroke="#4169e1" stroke-width="2"/></svg>',
    'Calisthenics': '<svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="16" cy="8" r="3" stroke="#32cd32" stroke-width="2" fill="none"/><path d="M8 24c0-4 3-8 8-8s8 4 8 8" stroke="#32cd32" stroke-width="2" fill="none"/><line x1="12" y1="16" x2="20" y2="16" stroke="#32cd32" stroke-width="2"/></svg>'
}

# Generalized for future skills
SKILL_XP_FUNCS = {
    'Reading': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Pages',
        'xp_per_unit': 1
    },
    'Studying': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Hours',
        'xp_per_unit': 12
    },
    'Workout': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Workouts',
        'xp_per_unit': 12
    },
    'Cardio': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Hours',
        'xp_per_unit': 50
    },
    'Leetcode': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Questions',
        'xp_per_unit': 60
    },
    'Flexibility': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Minutes',
        'xp_per_unit': 2
    },
    'No Sugar': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Days',
        'xp_per_unit': 28
    },
    'Read Paper': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Papers',
        'xp_per_unit': 70
    },
    'Calisthenics': {
        'xp_for_level': xp_for_level_reading,
        'level_for_xp': level_for_xp_reading,
        'unit': 'Exercises',
        'xp_per_unit': 1,
        'exercise_types': {
            'pushups': 1,
            'situps': 1,
            'squats': 1,
            'pullups': 5,
            'planks': 3
        }
    },
    # Add more skills here later
}

def get_grade_and_color(level):
    if level >= 99:
        return 'Master', 'gold'
    elif level >= 85:
        return 'Elite', 'orange'
    elif level >= 75:
        return 'Expert', 'purple'
    elif level >= 50:
        return 'Competent', 'blue'
    else:
        return 'Rookie', 'saddlebrown'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_id INTEGER NOT NULL,
            description TEXT,
            xp_gained INTEGER NOT NULL,
            exercise_type TEXT,
            units_logged REAL DEFAULT 0,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(skill_id) REFERENCES skills(id)
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS skill_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_id INTEGER NOT NULL,
            total_units REAL DEFAULT 0,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(skill_id) REFERENCES skills(id),
            UNIQUE(skill_id)
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS calisthenics_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_id INTEGER NOT NULL,
            exercise_type TEXT NOT NULL,
            total_count REAL DEFAULT 0,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(skill_id) REFERENCES skills(id),
            UNIQUE(skill_id, exercise_type)
        )''')
        
        # Add units_logged column to existing logs table if it doesn't exist
        try:
            cursor.execute('SELECT units_logged FROM logs LIMIT 1')
        except sqlite3.OperationalError:
            cursor.execute('ALTER TABLE logs ADD COLUMN units_logged REAL DEFAULT 0')
        

        
        # Add default skills if they don't exist
        default_skills = [
            'Reading', 'Studying', 'Workout', 'Cardio', 'Leetcode', 
            'Flexibility', 'No Sugar', 'Read Paper', 'Calisthenics'
        ]
        
        for skill_name in default_skills:
            cursor.execute('SELECT id FROM skills WHERE name = ?', (skill_name,))
            if not cursor.fetchone():
                cursor.execute('INSERT INTO skills (name, xp) VALUES (?, ?)', (skill_name, 0))
        
        # Migrate existing data to calculate totals
        cursor.execute('SELECT id, name, xp FROM skills')
        skills = cursor.fetchall()
        for (skill_id, skill_name, xp) in skills:
            # Check if totals already exist for this skill
            cursor.execute('SELECT id FROM skill_totals WHERE skill_id = ?', (skill_id,))
            if not cursor.fetchone():
                # Calculate total from existing logs
                cursor.execute('SELECT COALESCE(SUM(units_logged), 0) FROM logs WHERE skill_id = ?', (skill_id,))
                total_result = cursor.fetchone()
                total_units = total_result[0] if total_result else 0
                
                # Convert existing XP to equivalent units and add to total
                xp_func = SKILL_XP_FUNCS.get(skill_name.strip().title())
                if xp_func and xp > 0:
                    # Calculate equivalent units from XP
                    equivalent_units = xp / xp_func['xp_per_unit']
                    total_units += equivalent_units
                
                cursor.execute('INSERT INTO skill_totals (skill_id, total_units) VALUES (?, ?)', (skill_id, total_units))
        
        db.commit()
        
        # Update existing totals with XP conversion
        cursor.execute('SELECT id, name, xp FROM skills')
        skills = cursor.fetchall()
        for (skill_id, skill_name, xp) in skills:
            xp_func = SKILL_XP_FUNCS.get(skill_name.strip().title())
            if xp_func and xp > 0:
                # Calculate equivalent units from XP
                equivalent_units = xp / xp_func['xp_per_unit']
                
                # Check if totals exist and update them
                cursor.execute('SELECT total_units FROM skill_totals WHERE skill_id = ?', (skill_id,))
                total_row = cursor.fetchone()
                if total_row:
                    # Update existing total with XP conversion
                    current_total = total_row[0]
                    # Only add the XP conversion if it's not already included
                    # We'll assume if total_units is less than equivalent_units, it needs updating
                    if current_total < equivalent_units:
                        new_total = equivalent_units
                        cursor.execute('UPDATE skill_totals SET total_units = ? WHERE skill_id = ?', (new_total, skill_id))
        
        db.commit()
        
        # Migrate existing Calisthenics logs to populate calisthenics_totals
        cursor.execute('SELECT id FROM skills WHERE name = ?', ('Calisthenics',))
        calisthenics_skill = cursor.fetchone()
        if calisthenics_skill:
            calisthenics_id = calisthenics_skill[0]
            # Check if calisthenics_totals already has data
            cursor.execute('SELECT COUNT(*) FROM calisthenics_totals WHERE skill_id = ?', (calisthenics_id,))
            if cursor.fetchone()[0] == 0:
                # Populate calisthenics_totals from existing logs
                cursor.execute('SELECT exercise_type, SUM(units_logged) FROM logs WHERE skill_id = ? AND exercise_type IS NOT NULL GROUP BY exercise_type', (calisthenics_id,))
                exercise_totals = cursor.fetchall()
                for exercise_type, total_count in exercise_totals:
                    if exercise_type and total_count:
                        cursor.execute('INSERT INTO calisthenics_totals (skill_id, exercise_type, total_count, last_updated) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', 
                                     (calisthenics_id, exercise_type, total_count))
        
        db.commit()

@app.route('/', methods=['GET', 'POST'])
def index():
    db = get_db()
    cursor = db.cursor()
    # Handle progress logging from dashboard
    if request.method == 'POST':
        skill_id = int(request.form['skill_id'])
        cursor.execute('SELECT name FROM skills WHERE id = ?', (skill_id,))
        skill_row = cursor.fetchone()
        if skill_row:
            skill_name = skill_row[0]
            xp_func = SKILL_XP_FUNCS.get(skill_name.strip().title())
            
            # Handle Calisthenics with exercise types
            if skill_name.strip().title() == 'Calisthenics' and 'exercise_type' in request.form:
                exercise_type = request.form['exercise_type']
                units = float(request.form['units'])
                if exercise_type in xp_func.get('exercise_types', {}):
                    xp_gained = units * xp_func['exercise_types'][exercise_type]
                    description = f"{units} {exercise_type}"
                else:
                    xp_gained = units * xp_func['xp_per_unit']
                    description = f"{units} exercises"
                cursor.execute('INSERT INTO logs (skill_id, description, xp_gained, exercise_type, units_logged) VALUES (?, ?, ?, ?, ?)', 
                             (skill_id, description, xp_gained, exercise_type, units))
                
                # Update individual exercise totals for Calisthenics
                cursor.execute('INSERT OR REPLACE INTO calisthenics_totals (skill_id, exercise_type, total_count, last_updated) VALUES (?, ?, COALESCE((SELECT total_count FROM calisthenics_totals WHERE skill_id = ? AND exercise_type = ?), 0) + ?, CURRENT_TIMESTAMP)', 
                             (skill_id, exercise_type, skill_id, exercise_type, units))
            else:
                # Handle regular skills
                units = float(request.form['units'])
                if xp_func:
                    xp_gained = units * xp_func['xp_per_unit']
                else:
                    xp_gained = units # fallback
                cursor.execute('INSERT INTO logs (skill_id, description, xp_gained, units_logged) VALUES (?, ?, ?, ?)', 
                             (skill_id, f"{units} {xp_func['unit'] if xp_func else 'units'}", xp_gained, units))
            
            cursor.execute('UPDATE skills SET xp = xp + ? WHERE id = ?', (xp_gained, skill_id))
            
            # Update skill totals (for non-Calisthenics skills)
            if skill_name.strip().title() != 'Calisthenics':
                cursor.execute('INSERT OR REPLACE INTO skill_totals (skill_id, total_units, last_updated) VALUES (?, COALESCE((SELECT total_units FROM skill_totals WHERE skill_id = ?), 0) + ?, CURRENT_TIMESTAMP)', 
                             (skill_id, skill_id, units))
            db.commit()
        return redirect(url_for('index'))
    cursor.execute('SELECT id, name, xp FROM skills')
    skills = cursor.fetchall()
    skills_data = []
    for skill in skills:
        skill_id, name, xp = skill
        xp_func = SKILL_XP_FUNCS.get(name.strip().title())
        if xp_func:
            level = xp_func['level_for_xp'](xp)
            current_level_xp = xp_func['xp_for_level'](level)
            next_level_xp = xp_func['xp_for_level'](level + 1)
            unit = xp_func['unit']
        else:
            level = level_for_xp(xp)
            current_level_xp = xp_for_level(level)
            next_level_xp = xp_for_level(level + 1)
            unit = 'Units'
        progress = 0
        if next_level_xp > current_level_xp:
            progress = int(100 * (xp - current_level_xp) / (next_level_xp - current_level_xp))
        grade, grade_color = get_grade_and_color(level)
        
        # Get icon for the skill
        icon_svg = SKILL_ICONS.get(name.strip().title(), '')
        icon_base64 = base64.b64encode(icon_svg.encode('utf-8')).decode('utf-8') if icon_svg else ''
        
        skill_data = {
            'id': skill_id,
            'name': name,
            'xp': xp,
            'level': level,
            'progress': progress,
            'unit': unit,
            'grade': grade,
            'grade_color': grade_color,
            'icon_base64': icon_base64
        }
        
        # Add exercise types for Calisthenics
        if name.strip().title() == 'Calisthenics':
            skill_data['exercise_types'] = xp_func.get('exercise_types', {})
            # Get individual exercise totals for Calisthenics
            cursor.execute('SELECT exercise_type, total_count FROM calisthenics_totals WHERE skill_id = ?', (skill_id,))
            exercise_totals = cursor.fetchall()
            skill_data['exercise_totals'] = {row[0]: row[1] for row in exercise_totals}
            skill_data['total_units'] = 0  # Set to 0 for Calisthenics since we use exercise_totals
        else:
            # Get total units for non-Calisthenics skills
            cursor.execute('SELECT total_units FROM skill_totals WHERE skill_id = ?', (skill_id,))
            total_row = cursor.fetchone()
            skill_data['total_units'] = total_row[0] if total_row else 0
            skill_data['exercise_totals'] = {}  # Empty dict for non-Calisthenics skills
        
        skills_data.append(skill_data)
    return render_template('index.html', skills=skills_data)

@app.route('/add_skill', methods=['GET', 'POST'])
def add_skill():
    if request.method == 'POST':
        name = request.form['name']
        if name:
            db = get_db()
            cursor = db.cursor()
            cursor.execute('INSERT INTO skills (name, xp) VALUES (?, ?)', (name, 0))
            db.commit()
            return redirect(url_for('index'))
    return render_template('add_skill.html')

@app.route('/edit_skill/<int:skill_id>', methods=['GET', 'POST'])
def edit_skill(skill_id):
    db = get_db()
    cursor = db.cursor()
    if request.method == 'POST':
        name = request.form['name']
        if name:
            cursor.execute('UPDATE skills SET name = ? WHERE id = ?', (name, skill_id))
            db.commit()
            return redirect(url_for('index'))
    cursor.execute('SELECT id, name FROM skills WHERE id = ?', (skill_id,))
    skill = cursor.fetchone()
    if not skill:
        return redirect(url_for('index'))
    return render_template('edit_skill.html', skill={'id': skill[0], 'name': skill[1]})

@app.route('/delete_skill/<int:skill_id>', methods=['POST'])
def delete_skill(skill_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM skills WHERE id = ?', (skill_id,))
    db.commit()
    return redirect(url_for('index'))

@app.route('/skill/<int:skill_id>')
def skill_detail(skill_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id, name, xp FROM skills WHERE id = ?', (skill_id,))
    skill = cursor.fetchone()
    if not skill:
        return redirect(url_for('index'))
    skill_id, name, xp = skill
    xp_func = SKILL_XP_FUNCS.get(name.strip().title())
    if xp_func:
        level = xp_func['level_for_xp'](xp)
        current_level_xp = xp_func['xp_for_level'](level)
        next_level_xp = xp_func['xp_for_level'](level + 1)
        unit = xp_func['unit']
    else:
        level = level_for_xp(xp)
        current_level_xp = xp_for_level(level)
        next_level_xp = xp_for_level(level + 1)
        unit = 'Units'
    progress = 0
    if next_level_xp > current_level_xp:
        progress = int(100 * (xp - current_level_xp) / (next_level_xp - current_level_xp))
    grade, grade_color = get_grade_and_color(level)
    cursor.execute('SELECT id, xp_gained, timestamp, exercise_type, description, units_logged FROM logs WHERE skill_id = ? ORDER BY timestamp DESC', (skill_id,))
    logs = cursor.fetchall()
    
    # Get totals for this skill
    if name.strip().title() == 'Calisthenics':
        # Get individual exercise totals for Calisthenics
        cursor.execute('SELECT exercise_type, total_count FROM calisthenics_totals WHERE skill_id = ?', (skill_id,))
        exercise_totals = cursor.fetchall()
        exercise_totals_dict = {row[0]: row[1] for row in exercise_totals}
        total_units = 0  # Set to 0 for Calisthenics since we use exercise_totals instead
    else:
        # Get total units for non-Calisthenics skills
        cursor.execute('SELECT total_units FROM skill_totals WHERE skill_id = ?', (skill_id,))
        total_row = cursor.fetchone()
        total_units = total_row[0] if total_row else 0
        exercise_totals_dict = {}
    
    return render_template('skill_detail.html', skill={
        'id': skill_id,
        'name': name,
        'xp': xp,
        'level': level,
        'progress': progress,
        'unit': unit,
        'grade': grade,
        'grade_color': grade_color,
        'total_units': total_units,
        'exercise_totals': exercise_totals_dict
    }, logs=logs)

@app.route('/delete_log/<int:log_id>/<int:skill_id>', methods=['POST'])
def delete_log(log_id, skill_id):
    db = get_db()
    cursor = db.cursor()
    # Get the XP gained and units from this log
    cursor.execute('SELECT xp_gained, units_logged FROM logs WHERE id = ?', (log_id,))
    row = cursor.fetchone()
    if row:
        xp_gained, units_logged = row
        # Subtract XP from the skill
        cursor.execute('UPDATE skills SET xp = xp - ? WHERE id = ?', (xp_gained, skill_id))
        # Subtract units from totals
        cursor.execute('UPDATE skill_totals SET total_units = total_units - ? WHERE skill_id = ?', (units_logged, skill_id))
        
        # If it's a Calisthenics exercise, also subtract from exercise totals
        cursor.execute('SELECT exercise_type FROM logs WHERE id = ?', (log_id,))
        exercise_row = cursor.fetchone()
        if exercise_row and exercise_row[0]:
            exercise_type = exercise_row[0]
            cursor.execute('UPDATE calisthenics_totals SET total_count = total_count - ? WHERE skill_id = ? AND exercise_type = ?', 
                         (units_logged, skill_id, exercise_type))
        # Delete the log
        cursor.execute('DELETE FROM logs WHERE id = ?', (log_id,))
        db.commit()
    return redirect(url_for('skill_detail', skill_id=skill_id))

@app.route('/relapse_no_sugar/<int:skill_id>', methods=['POST'])
def relapse_no_sugar(skill_id):
    db = get_db()
    cursor = db.cursor()
    # Get the most recent log for this skill
    cursor.execute('SELECT id, xp_gained FROM logs WHERE skill_id = ? ORDER BY timestamp DESC LIMIT 1', (skill_id,))
    row = cursor.fetchone()
    if row:
        log_id, xp_gained = row
        relapse_xp = -abs(xp_gained)
        # Subtract half the XP from the skill
        cursor.execute('UPDATE skills SET xp = xp + ? WHERE id = ?', (relapse_xp, skill_id))
        # Add a new log entry for the relapse
        cursor.execute('INSERT INTO logs (skill_id, description, xp_gained) VALUES (?, ?, ?)', (skill_id, 'Relapse', relapse_xp))
        db.commit()
    return redirect(url_for('skill_detail', skill_id=skill_id))

@app.route('/migrate_calisthenics_totals', methods=['POST'])
def migrate_calisthenics_totals():
    db = get_db()
    cursor = db.cursor()
    
    # Find Calisthenics skill
    cursor.execute('SELECT id FROM skills WHERE name = ?', ('Calisthenics',))
    calisthenics_skill = cursor.fetchone()
    if calisthenics_skill:
        calisthenics_id = calisthenics_skill[0]
        
        # Clear existing totals
        cursor.execute('DELETE FROM calisthenics_totals WHERE skill_id = ?', (calisthenics_id,))
        
        # Calculate totals from existing logs
        cursor.execute('SELECT exercise_type, SUM(units_logged) FROM logs WHERE skill_id = ? AND exercise_type IS NOT NULL GROUP BY exercise_type', (calisthenics_id,))
        exercise_totals = cursor.fetchall()
        
        for exercise_type, total_count in exercise_totals:
            if exercise_type and total_count:
                cursor.execute('INSERT INTO calisthenics_totals (skill_id, exercise_type, total_count, last_updated) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', 
                             (calisthenics_id, exercise_type, total_count))
        
        db.commit()
    
    return redirect(url_for('index'))

@app.route('/convert_xp_to_units', methods=['POST'])
def convert_xp_to_units():
    db = get_db()
    cursor = db.cursor()
    
    # Get all skills and convert their XP to equivalent units
    cursor.execute('SELECT id, name, xp FROM skills')
    skills = cursor.fetchall()
    
    for (skill_id, skill_name, xp) in skills:
        xp_func = SKILL_XP_FUNCS.get(skill_name.strip().title())
        if xp_func and xp > 0:
            if skill_name.strip().title() == 'Calisthenics':
                # For Calisthenics, distribute XP across exercise types
                exercise_types = xp_func.get('exercise_types', {})
                if exercise_types:
                    # Distribute XP evenly across exercise types
                    total_xp_per_exercise = xp / len(exercise_types)
                    for exercise_type in exercise_types:
                        equivalent_count = int(total_xp_per_exercise / exercise_types[exercise_type])
                        cursor.execute('INSERT OR REPLACE INTO calisthenics_totals (skill_id, exercise_type, total_count, last_updated) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', 
                                     (skill_id, exercise_type, equivalent_count))
            else:
                # Calculate equivalent units from XP for other skills
                equivalent_units = xp / xp_func['xp_per_unit']
                
                # Update or insert totals
                cursor.execute('INSERT OR REPLACE INTO skill_totals (skill_id, total_units, last_updated) VALUES (?, ?, CURRENT_TIMESTAMP)', 
                             (skill_id, equivalent_units))
    
    db.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()  # Always run init_db to ensure default skills exist
    app.run(debug=True) 