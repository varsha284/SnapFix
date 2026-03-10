from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
from datetime import datetime
import uuid
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_this'  # Change this to a random secret key

# Admin credentials
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# Configure upload folder
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',  # Change to your MySQL username
    'password': 'ROOT',  # Change to your MySQL password
    'database': 'snapfix_db'
}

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

# Create database tables on startup
with app.app_context():
    create_tables()

# Landing page
@app.route('/')
def landing():
    return render_template('landing.html')

# Home route
@app.route('/home')
def index():
    if 'user_logged_in' not in session:
        return redirect(url_for('user_login'))
    return render_template('index.html')

# User login
@app.route('/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        
        session['user_logged_in'] = True
        session['user_email'] = email
        session['user_name'] = name
        flash('Login successful!', 'success')
        return redirect(url_for('index'))
    
    return render_template('login.html')

# Admin login
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash('Admin login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials', 'error')
    
    return render_template('admin/login.html')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('landing'))

# Route for reporting an issue
@app.route('/report', methods=['GET', 'POST'])
def report():
    if 'user_logged_in' not in session:
        return redirect(url_for('user_login'))
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        category = request.form.get('category')
        description = request.form.get('description')
        location = request.form.get('location')
        
        # Handle file upload
        photo = request.files.get('photo')
        filename = None
        if photo and photo.filename:
            # Generate unique filename
            ext = photo.filename.split('.')[-1]
            filename = f"{uuid.uuid4()}.{ext}"
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        # Generate complaint ID
        complaint_id = f"SNP{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Prepare data for database
        user_data = {
            'name': name,
            'email': email,
            'phone': phone
        }
        
        complaint_data = {
            'complaint_id': complaint_id,
            'category': category,
            'description': description,
            'location': location
        }
        
        # Save to database
        saved_id = save_complaint(user_data, complaint_data, filename)
        
        if saved_id:
            flash(f'Complaint {saved_id} submitted successfully!', 'success')
        else:
            flash('Error submitting complaint. Please try again.', 'error')
        
        return redirect(url_for('index'))
    
    return render_template('report.html')

# Admin dashboard route
@app.route('/admin')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    complaints = get_all_complaints()
    return render_template('admin/dashboard.html', complaints=complaints)

# Technician management routes
@app.route('/admin/technicians')
def manage_technicians():
    """Display all technicians"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    connection = get_db_connection()
    if not connection:
        return "Database connection error", 500
    
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Get all technicians with department names
        cursor.execute("""
            SELECT t.*, d.name as department_name 
            FROM technicians t
            LEFT JOIN departments d ON t.department_id = d.id
            ORDER BY t.created_at DESC
        """)
        technicians = cursor.fetchall()
        
        # Get departments for the add form
        cursor.execute("SELECT * FROM departments")
        departments = cursor.fetchall()
        
        return render_template('admin/technicians.html', technicians=technicians, departments=departments)
    except Exception as e:
        print(f"Error fetching technicians: {e}")
        return "Error loading technicians", 500
    finally:
        cursor.close()
        connection.close()

@app.route('/admin/technician/add', methods=['POST'])
def add_technician():
    """Add a new technician"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        department_id = request.form.get('department_id')
        
        connection = get_db_connection()
        if not connection:
            flash('Database connection error', 'error')
            return redirect(url_for('manage_technicians'))
        
        cursor = connection.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO technicians (name, email, phone, department_id, status)
                VALUES (%s, %s, %s, %s, 'available')
            """, (name, email, phone, department_id))
            connection.commit()
            flash('Technician added successfully!', 'success')
        except Exception as e:
            connection.rollback()
            flash(f'Error adding technician: {e}', 'error')
        finally:
            cursor.close()
            connection.close()
        
        return redirect(url_for('manage_technicians'))

# View single complaint
@app.route('/admin/complaint/<int:complaint_id>')
def view_complaint(complaint_id):
    """View complaint details"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    print(f"=== Accessing view_complaint for ID: {complaint_id} ===")
    
    connection = get_db_connection()
    if not connection:
        flash('Database connection error', 'error')
        return redirect(url_for('admin_dashboard'))
    
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Get complaint details
        cursor.execute("""
            SELECT c.*, u.name as user_name, u.email, u.phone, u.id as user_id
            FROM complaints c
            JOIN users u ON c.user_id = u.id
            WHERE c.id = %s
        """, (complaint_id,))
        complaint = cursor.fetchone()
        
        if not complaint:
            flash('Complaint not found', 'error')
            return redirect(url_for('admin_dashboard'))
        
        # Get available technicians for the complaint's category
        cursor.execute("""
            SELECT t.*, d.name as department_name 
            FROM technicians t
            JOIN departments d ON t.department_id = d.id
            WHERE d.name = %s AND t.status = 'available'
        """, (complaint['category'],))
        available_technicians = cursor.fetchall()
        
        # Get status updates
        cursor.execute("""
            SELECT * FROM status_updates 
            WHERE complaint_id = %s 
            ORDER BY created_at DESC
        """, (complaint_id,))
        status_updates = cursor.fetchall()
        
        return render_template('admin/view_complaint.html', 
                             complaint=complaint, 
                             technicians=available_technicians,
                             status_updates=status_updates)
    except Exception as e:
        print(f"Error fetching complaint: {e}")
        flash('Error loading complaint details', 'error')
        return redirect(url_for('admin_dashboard'))
    finally:
        cursor.close()
        connection.close()

# Assign technician to complaint
@app.route('/admin/complaint/<int:complaint_id>/assign', methods=['POST'])
def assign_technician(complaint_id):
    """Assign a technician to a complaint"""
    technician_id = request.form.get('technician_id')
    
    connection = get_db_connection()
    if not connection:
        flash('Database connection error', 'error')
        return redirect(url_for('view_complaint', complaint_id=complaint_id))
    
    cursor = connection.cursor()
    
    try:
        # Start transaction
        connection.start_transaction()
        
        # Update complaint with technician and change status to assigned
        cursor.execute("""
            UPDATE complaints 
            SET technician_id = %s, status = 'assigned', department = (
                SELECT d.name 
                FROM technicians t
                JOIN departments d ON t.department_id = d.id
                WHERE t.id = %s
            )
            WHERE id = %s
        """, (technician_id, technician_id, complaint_id))
        
        # Update technician status to busy
        cursor.execute("""
            UPDATE technicians 
            SET status = 'busy' 
            WHERE id = %s
        """, (technician_id,))
        
        # Add status update
        cursor.execute("""
            INSERT INTO status_updates (complaint_id, status, remarks, updated_by)
            VALUES (%s, 'assigned', 'Technician assigned to complaint', 'Admin')
        """, (complaint_id,))
        
        connection.commit()
        flash('Technician assigned successfully!', 'success')
    except Exception as e:
        connection.rollback()
        flash(f'Error assigning technician: {e}', 'error')
    finally:
        cursor.close()
        connection.close()
    
    return redirect(url_for('view_complaint', complaint_id=complaint_id))

# Update complaint status
@app.route('/admin/complaint/<int:complaint_id>/status', methods=['POST'])
def update_status(complaint_id):
    """Update complaint status"""
    new_status = request.form.get('status')
    remarks = request.form.get('remarks', '')
    
    connection = get_db_connection()
    if not connection:
        flash('Database connection error', 'error')
        return redirect(url_for('view_complaint', complaint_id=complaint_id))
    
    cursor = connection.cursor()
    
    try:
        # Start transaction
        connection.start_transaction()
        
        # Update complaint status
        cursor.execute("""
            UPDATE complaints 
            SET status = %s 
            WHERE id = %s
        """, (new_status, complaint_id))
        
        # If resolved, make technician available again
        if new_status == 'resolved':
            cursor.execute("""
                UPDATE technicians t
                JOIN complaints c ON t.id = c.technician_id
                SET t.status = 'available'
                WHERE c.id = %s
            """, (complaint_id,))
        
        # Add status update
        cursor.execute("""
            INSERT INTO status_updates (complaint_id, status, remarks, updated_by)
            VALUES (%s, %s, %s, 'Admin')
        """, (complaint_id, new_status, remarks))
        
        connection.commit()
        flash(f'Status updated to {new_status}!', 'success')
    except Exception as e:
        connection.rollback()
        flash(f'Error updating status: {e}', 'error')
    finally:
        cursor.close()
        connection.close()
    
    return redirect(url_for('view_complaint', complaint_id=complaint_id))

# Test route
@app.route('/test-db')
def test_db():
    """Temporary route to test database connection"""
    conn = get_db_connection()
    if conn:
        conn.close()
        return "Database connected successfully!"
    else:
        return "Database connection failed!"

if __name__ == '__main__':
    app.run(debug=True)