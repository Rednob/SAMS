from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from app.config import Config
import os
import logging
from logging.handlers import RotatingFileHandler


db = SQLAlchemy()
migrate = Migrate()
cors = CORS()


def create_app():

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(Config)

    # Initialize database
    db.init_app(app)

    # Enable migrations
    migrate.init_app(app, db)

    # Initialize CORS
    cors.init_app(app, supports_credentials=True)

    # Import models before migrations
    from app import models

    # Register routes
    from app.routes import main
    app.register_blueprint(main)

    # Register error handlers
    register_error_handlers(app)

    # Setup logging
    setup_logging(app)

    # Create upload directories
    create_upload_directories(app)

    # =============================================
    # ADD FLASK SHELL CONTEXT (MOVED INSIDE FUNCTION)
    # =============================================
    @app.shell_context_processor
    def make_shell_context():
        """Add models to shell context for easy debugging"""
        from app.models import (
            User, Show, Seat, Ticket, Sale, Expense,
            ShowSalesperson, Conversation, ChatMessage
        )
        return {
            'db': db,
            'User': User,
            'Show': Show,
            'Seat': Seat,
            'Ticket': Ticket,
            'Sale': Sale,
            'Expense': Expense,
            'ShowSalesperson': ShowSalesperson,
            'Conversation': Conversation,
            'ChatMessage': ChatMessage
        }

    return app


# =====================================================
# ERROR HANDLERS
# =====================================================

def register_error_handlers(app):
    """Register custom error handlers"""

    @app.errorhandler(404)
    def page_not_found(e):
        return "Page not found", 404

    @app.errorhandler(500)
    def internal_server_error(e):
        app.logger.error(f'Server Error: {e}')
        return "Internal server error", 500

    @app.errorhandler(403)
    def forbidden(e):
        return "Access forbidden", 403

    @app.errorhandler(401)
    def unauthorized(e):
        return "Unauthorized", 401


# =====================================================
# LOGGING SETUP
# =====================================================

def setup_logging(app):
    """Setup application logging"""
    if not app.debug:
        # Create logs directory if it doesn't exist
        if not os.path.exists('logs'):
            try:
                os.mkdir('logs')
            except OSError:
                pass

        # File handler
        try:
            file_handler = RotatingFileHandler(
                'logs/sams.log',
                maxBytes=1024 * 1024 * 10,  # 10MB
                backupCount=10
            )
            file_handler.setLevel(logging.ERROR)

            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s '
                '[in %(pathname)s:%(lineno)d]'
            )
            file_handler.setFormatter(formatter)
            app.logger.addHandler(file_handler)
            app.logger.setLevel(logging.ERROR)

            # Log startup
            app.logger.info('SAMS Application Started')
        except Exception as e:
            print(f"Could not setup logging: {e}")


# =====================================================
# UPLOAD DIRECTORY CREATION
# =====================================================

def create_upload_directories(app):
    """Create necessary upload directories"""
    directories = [
        app.config.get('UPLOAD_FOLDER', 'app/static/uploads'),
        'app/static/images',
        'app/static/avatars',
        'logs'
    ]

    for directory in directories:
        if not os.path.exists(directory):
            try:
                os.makedirs(directory)
                print(f'✅ Created directory: {directory}')
            except OSError as e:
                print(f'❌ Failed to create directory {directory}: {e}')