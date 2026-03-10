import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG
from datetime import datetime

def get_db_connection():
    """Create and return a database connection"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def create_tables():
    """Create all necessary tables if they don't exist"""
    connection = get_db_connection()
    if not connection:
        print("Failed to connect to database")
        return False
    
    cursor = connection.cursor()
    
    try:
        # Create Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create Complaints table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INT AUTO_INCREMENT PRIMARY KEY,
                complaint_id VARCHAR(50) UNIQUE NOT NULL,
                user_id INT,
                category ENUM('road', 'electricity', 'garbage') NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                photo_path VARCHAR(255),
                status ENUM('pending', 'assigned', 'in_progress', 'resolved', 'rejected') DEFAULT 'pending',
                department VARCHAR(50),
                technician_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Create Departments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) UNIQUE NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create Technicians table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS technicians (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                phone VARCHAR(20),
                department_id INT,
                status ENUM('available', 'busy', 'offline') DEFAULT 'available',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (department_id) REFERENCES departments(id)
            )
        """)
        
        # Create Status Updates table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS status_updates (
                id INT AUTO_INCREMENT PRIMARY KEY,
                complaint_id INT NOT NULL,
                status VARCHAR(50) NOT NULL,
                remarks TEXT,
                updated_by VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (complaint_id) REFERENCES complaints(id)
            )
        """)
        
        # Insert default departments if they don't exist
        departments = [
            ('road', 'Road maintenance and repair department'),
            ('electricity', 'Electricity supply and maintenance department'),
            ('garbage', 'Waste management and cleaning department')
        ]
        
        for dept_name, dept_desc in departments:
            cursor.execute("""
                INSERT IGNORE INTO departments (name, description) 
                VALUES (%s, %s)
            """, (dept_name, dept_desc))
        
        connection.commit()
        print("Tables created successfully!")
        return True
        
    except Error as e:
        print(f"Error creating tables: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

def save_complaint(user_data, complaint_data, photo_filename):
    """Save a new complaint to the database"""
    connection = get_db_connection()
    if not connection:
        return None
    
    cursor = connection.cursor()
    
    try:
        # Start transaction
        connection.start_transaction()
        
        # Insert user
        cursor.execute("""
            INSERT INTO users (name, email, phone) 
            VALUES (%s, %s, %s)
        """, (user_data['name'], user_data['email'], user_data['phone']))
        
        user_id = cursor.lastrowid
        
        # Insert complaint
        cursor.execute("""
            INSERT INTO complaints (complaint_id, user_id, category, description, location, photo_path)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            complaint_data['complaint_id'],
            user_id,
            complaint_data['category'],
            complaint_data['description'],
            complaint_data['location'],
            photo_filename
        ))
        
        complaint_db_id = cursor.lastrowid
        
        # Insert initial status update
        cursor.execute("""
            INSERT INTO status_updates (complaint_id, status, remarks, updated_by)
            VALUES (%s, %s, %s, %s)
        """, (complaint_db_id, 'pending', 'Complaint submitted successfully', 'System'))
        
        connection.commit()
        return complaint_data['complaint_id']
        
    except Error as e:
        connection.rollback()
        print(f"Error saving complaint: {e}")
        return None
    finally:
        cursor.close()
        connection.close()

def get_all_complaints():
    """Retrieve all complaints with user details"""
    connection = get_db_connection()
    if not connection:
        return []
    
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT c.*, u.name as user_name, u.email, u.phone,
                   d.name as department_name, t.name as technician_name
            FROM complaints c
            JOIN users u ON c.user_id = u.id
            LEFT JOIN departments d ON c.department = d.name
            LEFT JOIN technicians t ON c.technician_id = t.id
            ORDER BY c.created_at DESC
        """)
        
        complaints = cursor.fetchall()
        return complaints
        
    except Error as e:
        print(f"Error fetching complaints: {e}")
        return []
    finally:
        cursor.close()
        connection.close()
        