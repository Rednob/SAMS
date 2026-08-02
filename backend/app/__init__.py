from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from app.config import Config


db = SQLAlchemy()
migrate = Migrate()



def create_app():

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(Config)


    # Initialize database
    db.init_app(app)

    # Enable migrations
    migrate.init_app(
        app,
        db
    )


    # Import models before migrations
    from app import models


    # Register routes
    from app.routes import main

    app.register_blueprint(main)


    return app