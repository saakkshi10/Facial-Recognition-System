CREATE DATABASE IF NOT EXISTS criminal_db;
USE criminal_db;

CREATE TABLE IF NOT EXISTS administrators (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS criminals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    alias VARCHAR(50),
    dob DATE,
    gender ENUM('Male', 'Female', 'Other'),
    blood_group VARCHAR(10),
    crime_details TEXT,
    danger_level ENUM('Low', 'Medium', 'High', 'Extreme') DEFAULT 'Medium',
    image_path VARCHAR(255),
    face_encoding TEXT, -- Stored as comma-separated string or JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS search_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    image_captured VARCHAR(255),
    match_found BOOLEAN,
    criminal_id INT NULL,
    match_percentage FLOAT NULL,
    search_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (criminal_id) REFERENCES criminals(id) ON DELETE SET NULL
);

-- Insert a default admin (password is 'admin123' hashed with SHA256, but here we'll use a placeholder or werkzeug generated hash)
-- password: scrypt:32768:8:1$n4F7z... (will be created in app via python)
