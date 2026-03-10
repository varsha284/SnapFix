import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG

def fix_database():
    """Fix the database schema by adding missing columns"""
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor()
    
    try:
        # Check if phone column exists in users table
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        result = cursor.fetchone()
        
        if not result:
            print("Adding phone column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN phone VARCHAR(20) AFTER email")
        
        # Check other potential missing columns
        cursor.execute("SHOW COLUMNS FROM complaints LIKE 'department'")
        result = cursor.fetchone()
        
        if not result:
            print("Adding department column to complaints table...")
            cursor.execute("ALTER TABLE complaints ADD COLUMN department VARCHAR(50) AFTER status")
        
        cursor.execute("SHOW COLUMNS FROM complaints LIKE 'technician_id'")
        result = cursor.fetchone()
        
        if not result:
            print("Adding technician_id column to complaints table...")
            cursor.execute("ALTER TABLE complaints ADD COLUMN technician_id INT AFTER department")
        
        connection.commit()
        print("Database schema fixed successfully!")
        
        # Verify the users table structure
        cursor.execute("DESCRIBE users")
        print("\nUsers table structure:")
        for column in cursor.fetchall():
            print(f"  {column[0]} - {column[1]}")
            
    except Error as e:
        print(f"Error fixing database: {e}")
    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    fix_database()