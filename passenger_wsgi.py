"""
Passenger WSGI Entry Point for cPanel
This file is required by Passenger (used by cPanel) to run Flask applications
"""
import sys
import os

# Get the application directory
INTERP = os.path.join(os.environ['HOME'], 'virtualenv', 'saham', '3.9', 'bin', 'python3')
if sys.executable != INTERP:
    os.execl(INTERP, INTERP, *sys.argv)

# Add application directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

# Import Flask app
from app import app as application

# This is required by Passenger
if __name__ == '__main__':
    application.run()
