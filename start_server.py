#!/usr/bin/env python3
"""
Startup script for the South African Exam Simulator
This script sets up the database and starts both Django and FastAPI servers
"""

import os
import sys
import subprocess
import time
import threading
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_simulator.settings')

def run_django_server():
    """Run Django development server"""
    print("Starting Django server...")
    subprocess.run([
        sys.executable, 'manage.py', 'runserver', '0.0.0.0:8000'
    ])

def run_fastapi_server():
    """Run FastAPI server"""
    print("Starting FastAPI server...")
    subprocess.run([
        sys.executable, '-m', 'uvicorn', 'api.fastapi_app:app', 
        '--host', '0.0.0.0', '--port', '8001', '--reload'
    ])

def setup_database():
    """Set up the database and initial data"""
    print("Setting up database...")
    
    # Run migrations
    subprocess.run([sys.executable, 'manage.py', 'migrate'])
    
    # Set up initial data
    subprocess.run([sys.executable, 'manage.py', 'setup_initial_data'])
    
    # Create superuser if it doesn't exist
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            print("Creating admin user...")
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            print("Admin user created: username=admin, password=admin123")
    except Exception as e:
        print(f"Error creating admin user: {e}")

def main():
    """Main function"""
    print("=" * 60)
    print("South African Exam Simulator")
    print("=" * 60)
    
    # Setup database
    setup_database()
    
    print("\nStarting servers...")
    print("Django server will run on: http://localhost:8000")
    print("FastAPI server will run on: http://localhost:8001")
    print("Admin interface: http://localhost:8000/admin")
    print("\nPress Ctrl+C to stop all servers")
    print("=" * 60)
    
    try:
        # Start Django server in a separate thread
        django_thread = threading.Thread(target=run_django_server, daemon=True)
        django_thread.start()
        
        # Wait a moment for Django to start
        time.sleep(2)
        
        # Start FastAPI server in the main thread
        run_fastapi_server()
        
    except KeyboardInterrupt:
        print("\nShutting down servers...")
        sys.exit(0)

if __name__ == '__main__':
    main()
