#!/usr/bin/env python3
"""
Setup script for Content Moderation Service
"""
import os
import subprocess
import sys
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return False

def setup_environment():
    """Set up the environment"""
    print("🚀 Setting up Content Moderation Service...")
    
    # Check if .env file exists
    if not os.path.exists(".env"):
        print("📝 Creating .env file from template...")
        if os.path.exists("env.example"):
            with open("env.example", "r") as src:
                with open(".env", "w") as dst:
                    dst.write(src.read())
            print("✅ .env file created. Please update with your API keys.")
        else:
            print("❌ env.example file not found!")
            return False
    
    # Install Python dependencies
    if not run_command("pip install -r requirements.txt", "Installing Python dependencies"):
        return False
    
    # Initialize Alembic
    if not run_command("alembic init alembic", "Initializing Alembic migrations"):
        return False
    
    # Create initial migration
    if not run_command("alembic revision --autogenerate -m 'Initial migration'", "Creating initial migration"):
        return False
    
    print("✅ Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Update .env file with your API keys")
    print("2. Start PostgreSQL and Redis services")
    print("3. Run migrations: alembic upgrade head")
    print("4. Start the application: uvicorn app.main:app --reload")
    
    return True

if __name__ == "__main__":
    setup_environment()
