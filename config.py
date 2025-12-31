import os

# Folder where uploaded and processed files will be stored
UPLOAD_FOLDER = 'uploads'

# Secret key for session management
# You can override this with an environment variable for production
SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-key31')


