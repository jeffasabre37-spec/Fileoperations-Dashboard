#!/bin/bash

# Update package lists
pkg update -y

# Install Python and pip
pkg install python -y

# Install virtualenv for isolated environments
pip install virtualenv

# Create and activate a virtual environment
virtualenv venv
source venv/bin/activate

# (Optional) Upgrade pip inside the virtual environment only
pip install --upgrade pip

# Install required Python packages from requirements.txt
pip install -r requirements.txt

# Confirm installation
python --version
pip list

echo "Environment setup complete."
