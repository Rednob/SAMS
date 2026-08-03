from app import create_app
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create Flask application
app = create_app()

if __name__ == "__main__":
    # Get configuration from environment or use defaults
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    
    # Print startup information
    print("=" * 60)
    print("🎭 SAMS - Students Auditorium Management System")
    print("=" * 60)
    print(f"📍 Environment: {os.environ.get('FLASK_ENV', 'development')}")
    print(f"🌐 Host: {host}")
    print(f"🔌 Port: {port}")
    print(f"🐛 Debug Mode: {debug}")
    print(f"🗄️  Database: {app.config.get('SQLALCHEMY_DATABASE_URI', 'Not configured')}")
    print("=" * 60)
    print("🚀 Server starting...")
    print("=" * 60)
    
    # Run application
    app.run(
        host=host,
        port=port,
        debug=debug
    )