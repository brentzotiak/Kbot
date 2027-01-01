from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
import os

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET')
    
    CORS(app, origins=["http://localhost:5173"], supports_credentials=True)
    db.init_app(app)
    migrate.init_app(app, db)
    
    from app import routes
    app.register_blueprint(routes.bp)
    
    return app
