"""
Restaurant Inventory Management System - Application Factory
For Ghanaian Restaurants
"""

import os
from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_bcrypt import Bcrypt
from flask_limiter import Limiter
from flask_cors import CORS
from config import config
from flask_limiter.util import get_remote_address

# Initialize extensions
login_manager = LoginManager()
csrf = CSRFProtect()
bcrypt = Bcrypt()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name=None):
    """Application factory pattern"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    from app.models import db
    db.init_app(app)
    
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    csrf.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)
    CORS(app)
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.inventory import inventory_bp
    from app.routes.suppliers import suppliers_bp
    from app.routes.purchase_orders import purchase_orders_bp
    from app.routes.recipes import recipes_bp
    from app.routes.reports import reports_bp
    from app.routes.api import api_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(inventory_bp, url_prefix='/inventory')
    app.register_blueprint(suppliers_bp, url_prefix='/suppliers')
    app.register_blueprint(purchase_orders_bp, url_prefix='/purchase-orders')
    app.register_blueprint(recipes_bp, url_prefix='/recipes')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Create upload and export folders
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)
    os.makedirs(app.config.get('EXPORT_FOLDER', 'exports'), exist_ok=True)
    
    # Register template filters
    from app.utils import filters
    app.jinja_env.filters['format_ghs'] = filters.format_ghs
    app.jinja_env.filters['format_date'] = filters.format_date
    app.jinja_env.filters['format_datetime'] = filters.format_datetime
    app.jinja_env.filters['format_quantity'] = filters.format_quantity
    
    # Register context processors
    from app.utils import context_processors
    app.context_processor(context_processors.inject_config)
    app.context_processor(context_processors.inject_unread_alerts)
    
    # Create database tables
    with app.app_context():
        db.create_all()
        
        # Initialize default data
        from app.utils.seed_data import initialize_default_data
        initialize_default_data()
    
    return app


# User loader callback for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))
