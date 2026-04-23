# Real-Time Facial Recognition System for Criminal Identification

This is a complete, end-to-end full-stack college project built using Python (Flask), OpenCV, the `face_recognition` library, and MySQL. It captures live camera feeds or uploaded images, processes the human face to extract 128-dimensional encodings, and compares them against known criminal records in a secure MySQL database using Euclidean distance.

## Features
- **Real-Time Camera Integration:** Start a webcam session directly from the browser to scan faces.
- **Image Upload:** Upload a static image for face detection and matching.
- **Accurate Recognition:** Uses `dlib`'s state-of-the-art face recognition model (via `face_recognition` library) for 99.38% accuracy on Labeled Faces in the Wild.
- **Match Confidence:** Displays a confidence score percentage.
- **Admin Dashboard:** Secure login system (`username: admin`, `password: admin123`).
- **CRUD Operations:** Admins can insert new records, upload photos (system automatically extracts and stores the face encoding), view existing records, and delete records.
- **Search Logs:** Keeps a history of face searches with timestamps and match results.
- **Responsive UI:** Built using modern Bootstrap 5 and FontAwesome.

## Technology Stack
- **Backend:** Python + Flask
- **AI/CV Engine:** OpenCV + face_recognition + dlib + NumPy
- **Database:** MySQL
- **Frontend:** HTML5, CSS3, JavaScript (AJAX), Bootstrap 5

---

## Folder Structure

```text
CriminalIdentificationSystem/
│
├── app.py                     # Main Flask Application
├── requirements.txt           # Python dependencies
├── database.sql               # MySQL Schema creation script
│
├── utils/
│   └── face_utils.py          # Helper logic for extracting & matching faces
│
├── static/
│   ├── css/
│   │   └── style.css          # Custom styling
│   ├── js/
│   │   └── main.js            # Video capture and Ajax logic
│   └── dataset/               # Auto-created folder to store uploaded criminal photos
│
└── templates/
    ├── base.html              # Base Layout for UI
    ├── index.html             # Homepage / Camera Dashboard
    ├── login.html             # Admin Login page
    └── admin.html             # Admin Dashboard / Management Interface
```

---

## Setup & Installation Guide

### Prerequisites
1. **Python 3.8+** must be installed on your local machine.
2. **MySQL Server** (XAMPP, WAMP, or standalone MySQL) must be installed and running.
3. C++ Build Tools (specifically CMake) is required to install `dlib` which powers the `face_recognition` package. On Windows, install Visual Studio Build Tools with C++ workloads.

### Step 1: Clone the Project
Open your terminal and navigate to this folder.

### Step 2: Set up the Database
1. Open your MySQL client (like phpMyAdmin or MySQL Workbench).
2. Create a new database, run the `database.sql` script into it. Alternatively, copy-paste the contents of `database.sql` to execute the schema.
3. Wait for the `administrators`, `criminals`, and `search_logs` tables to generate.

### Step 3: Configure Database Connection
Open `app.py` and modify the following lines if your MySQL credentials differ:
```python
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = '' # <- Enter your MySQL Root Password here
DB_NAME = 'criminal_db'
```

### Step 4: Install Dependencies
It's highly recommended to use a virtual environment.
```bash
python -m venv venv
venv\Scripts\activate      # Windows

pip install -r requirements.txt
```

### Step 5: Run the Project
To start the application, simply execute the `app.py` file:
```bash
python app.py
```
*Note: On the first run, the app will automatically inject the default Admin account into the database.*

1. Open your browser and navigate to `http://127.0.0.1:5000/`.
2. Allow Camera permissions when prompted.

---

## How it Works / Standard Operating Procedure

1. **Adding Data (Training the Model):**
   - Head over to `http://127.0.0.1:5000/admin`.
   - Login with `admin` / `admin123`.
   - Go to "Add Record". Enter the criminal's details.
   - Upload a clear photo of the face.
   - *Behind the scenes:* The backend (`app.py` -> `utils.py`) extracts the mathematical measurements of the face using `face_recognition.face_encodings()` and serializes this 128D array into a string, which is saved in MySQL alongside the user's details.

2. **Identifying a Suspect:**
   - Go to the Home Page (`/`).
   - Start the webcam, look clearly at it, and click "Scan Face".
   - *Behind the scenes:* The frontend converts the webcam frame to a Base64 image via Canvas API. This payload is uploaded via AJAX to `/api/recognize`.
   - The backend retrieves all known JSON encodings from MySQL, reconstitutes them as NumPy arrays, and runs `face_recognition.face_distance()`.
   - It identifies the array with the smallest Euclidean distance (threshold < 0.6 indicates a match).
   - Results are instantly returned as JSON, and the frontend beautifully updates the DOM.

---

## Best Practices & Performance Optimizations included
- **Abstracting Code:** Notice how facial feature extraction logic is isolated in `utils/face_utils.py` making the codebase clean.
- **Serialization over Raw Files:** We store the 128D encodings in the MySQL database itself. This removes the need to painfully "retrain" a massive .xml or .h5 file every time you add a single user. It calculates matrix distance entirely in Ram instantly.
- **Asynchronous Front-End:** The matching process utilizes `fething/AJAX` rather than reloading the page, giving the project a seamless "App" feel.

## Future Scope (Bonus Enhancements)
- **Vector Database:** For databases > 1,000,000 records, standard iteration over MySQL is slow. Moving the storage of facial encodings to a Vector DB like `Pinecone` or `Milvus` can ensure millisecond search times.
- **Live Stream Tracking:** Adding OpenCV cascading continuously track the box around faces on the live stream and sending throttled webhooks for processing instead of requiring a manual "Scan Face" button click.
- **Cloud Infrastructure:** Hosting the frontend on Vercel, the DB on AWS RDS, and deploying the Flask API onto an AWS EC2 instance.
