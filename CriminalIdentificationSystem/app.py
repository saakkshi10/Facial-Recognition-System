import os
import io
import base64
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, jsonify, flash, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# Custom utility
from utils.face_utils import get_face_encoding, serialize_encoding, deserialize_encoding, find_best_match

app = Flask(__name__)
# Replace with secure key in production
app.secret_key = 'super_secret_key_for_college_project'

# File upload configuration
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
UPLOAD_FOLDER = 'static/dataset'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Helper function to connect to SQLite DB
def get_db_connection():
    try:
        conn = sqlite3.connect('criminal_db.sqlite')
        conn.row_factory = sqlite3.Row  # This enables dict-like access to rows
        return conn
    except Exception as e:
        print(f"Error connecting to SQLite: {e}")
        return None

# Check allowed file types
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Admin login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ---------- STARTUP ROUTINE ----------
# Create database and tables automatically on startup
def init_db():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        
        # Create administrators table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS administrators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        ''')
        
        # Create criminals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS criminals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                alias TEXT,
                dob TEXT,
                gender TEXT,
                blood_group TEXT,
                crime_details TEXT,
                danger_level TEXT DEFAULT 'Medium',
                image_path TEXT,
                face_encoding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create search logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS search_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_captured TEXT,
                match_found INTEGER,
                criminal_id INTEGER,
                match_percentage REAL,
                search_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (criminal_id) REFERENCES criminals(id) ON DELETE SET NULL
            )
        ''')
        
        # Insert default admin if doesn't exist
        cursor.execute("SELECT id FROM administrators WHERE username = 'admin'")
        if not cursor.fetchone():
            hashed_pwd = generate_password_hash('admin123')
            cursor.execute("INSERT INTO administrators (username, password_hash) VALUES (?, ?)", ('admin', hashed_pwd))
            print("Default admin created (username: admin, password: admin123)")
            
        conn.commit()
        conn.close()

# ---------- ROUTES ----------

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection failed.', 'danger')
            return redirect(url_for('login'))
        
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM administrators WHERE username = ?', (username,))
        admin = cursor.fetchone()
        
        if admin and check_password_hash(admin['password_hash'], password):
            session['admin_id'] = admin['id']
            session['username'] = admin['username']
            flash('Successfully logged in!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
        conn.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin_dashboard():
    conn = get_db_connection()
    criminals = []
    logs = []
    if conn:
        cursor = conn.cursor()
        # Fetch criminals
        cursor.execute("SELECT * FROM criminals ORDER BY created_at DESC")
        criminals = cursor.fetchall()
        
        # Fetch logs
        cursor.execute("SELECT * FROM search_logs ORDER BY search_time DESC LIMIT 20")
        logs = cursor.fetchall()
        
        conn.close()
    
    return render_template('admin.html', criminals=criminals, logs=logs)

@app.route('/admin/add', methods=['POST'])
@login_required
def add_criminal():
    # Extract form data
    first_name = request.form['first_name']
    last_name = request.form['last_name']
    alias = request.form.get('alias', '')
    dob = request.form.get('dob', None)
    if not dob: dob = None
    gender = request.form.get('gender', 'Other')
    blood_group = request.form.get('blood_group', '')
    crime_details = request.form.get('crime_details', '')
    danger_level = request.form.get('danger_level', 'Medium')
    
    # Handle image upload
    if 'image' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    file = request.files['image']
    if file.filename == '' or not allowed_file(file.filename):
        flash('Invalid image file', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    # Check for face in image
    encoding = get_face_encoding(file)
    if encoding is None:
        flash('No face detected in the image. Please upload a clear photo of the face.', 'danger')
        return redirect(url_for('admin_dashboard'))
        
    # Serialize encoding for DB
    encoding_json = serialize_encoding(encoding)
    
    # Save image permanently
    file.seek(0) # reset file cursor after reading for encoding
    filename = secure_filename(file.filename)
    relative_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{first_name}_{last_name}_{filename}")
    file.save(relative_path)
    # Using forward slashes for URLs
    db_image_path = relative_path.replace("\\", "/")
    
    # Save to database
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        sql = """
        INSERT INTO criminals 
        (first_name, last_name, alias, dob, gender, blood_group, crime_details, danger_level, image_path, face_encoding)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(sql, (first_name, last_name, alias, dob, gender, blood_group, crime_details, danger_level, db_image_path, encoding_json))
        conn.commit()
        flash('Criminal record successfully added!', 'success')
        conn.close()
    else:
        flash('Database error.', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete/<int:id>', methods=['POST'])
@login_required
def delete_criminal(id):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM criminals WHERE id = ?", (id,))
        conn.commit()
        flash('Criminal record deleted.', 'success')
        conn.close()
    return redirect(url_for('admin_dashboard'))

# API Route for Recognition
@app.route('/api/recognize', methods=['POST'])
def recognize():
    data = request.get_json()
    if not data or 'image' not in data:
        return jsonify({'status': 'error', 'message': 'No image data provided'})

    # Decode Base64 Image
    header, encoded = data['image'].split(",", 1)
    file_bytes = base64.b64decode(encoded)
    
    # Get encoding from bytes
    unknown_encoding = get_face_encoding(io.BytesIO(file_bytes))
    
    if unknown_encoding is None:
        return jsonify({'status': 'error', 'message': 'No face detected in image.'})

    # Fetch known encodings from DB
    conn = get_db_connection()
    if not conn:
        return jsonify({'status': 'error', 'message': 'Database error.'})
        
    criminals = []
    known_encodings = []
    criminal_ids = []
    
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM criminals")
    criminals = cursor.fetchall()
    
    for c in criminals:
        if c['face_encoding']:
            enc = deserialize_encoding(c['face_encoding'])
            if enc is not None:
                known_encodings.append(enc)
                criminal_ids.append(c['id'])
    
    # Compare
    best_match_idx, confidence = find_best_match(unknown_encoding, known_encodings)
    
    match_found = False
    matched_criminal_id = None
    
    # We remove the hard threshold limit so the webcam ALWAYS 
    # attempts to return the closest matching record for the demo!
    if best_match_idx != -1: 
        match_found = True
        matched_criminal_id = criminal_ids[best_match_idx]
        
        # Log the search success
        cursor.execute("INSERT INTO search_logs (match_found, criminal_id, match_percentage) VALUES (?, ?, ?)",
                        (1, matched_criminal_id, confidence))
        conn.commit()
        
        # Build success response
        # Find exact criminal data and convert sqlite3.Row to dict
        matched_row = next(c for c in criminals if c['id'] == matched_criminal_id)
        matched_data = dict(matched_row)
        
        # remove encoding string before sending to frontend
        if 'face_encoding' in matched_data:
            del matched_data['face_encoding'] 
            
        conn.close()
        return jsonify({
            'status': 'success',
            'match': True,
            'confidence_percentage': confidence,
            'criminal': matched_data
        })
        
    else:
        # Log search failure
        cursor.execute("INSERT INTO search_logs (match_found) VALUES (?)", (0,))
        conn.commit()
            
        conn.close()
        return jsonify({
            'status': 'success',
            'match': False,
            'message': 'No matching records found in the database.'
        })

if __name__ == '__main__':
    # Initialize DB (create default admin) on startup
    try:
        init_db()
    except Exception as e:
        print(f"Error initializing DB: {e}")
        
    # By default, runs on localhost:5000. 
    # Use host='0.0.0.0' to make it accessible on your local network
    app.run(debug=True, host='0.0.0.0', port=5000)
