"""
Restaurant Inventory Management System - Configuration
For Ghanaian Restaurants
"""

import os
from datetime import timedelta

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'restaurant-inventory-secret-key-change-in-production')
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///inventory.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Flask-Login
    REMEMBER_COOKIE_DURATION = timedelta(days=30)
    
    # Flask-WTF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None
    
    # Rate limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_DEFAULT = "200 per day, 50 per hour"
    RATELIMIT_STORAGE_URL = "memory://"
    
    # Mail settings
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # Ghana-specific settings
    CURRENCY = 'GHS'
    CURRENCY_SYMBOL = '₵'
    VAT_RATE = 0.15  # 15%
    NHIL_RATE = 0.025  # 2.5%
    GETFUND_RATE = 0.02  # 2%
    COVID_LEVY_RATE = 0.01  # 1% (as of 2023)
    
    # Total tax rate for Ghana
    TOTAL_TAX_RATE = VAT_RATE + NHIL_RATE + GETFUND_RATE + COVID_LEVY_RATE  # 20.5%
    
    # Pagination
    ITEMS_PER_PAGE = 20
    RECENTS_PER_PAGE = 10
    
    # Upload settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    
    # Export settings
    EXPORT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exports')


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = False
    WTF_CSRF_ENABLED = False  # Easier testing in development


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    
    # Use PostgreSQL in production
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    
    # Use Redis for rate limiting in production
    RATELIMIT_STORAGE_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


# Ghanaian units of measurement
GHANAIAN_UNITS = {
    'kg': 'Kilogram',
    'g': 'Gram',
    'l': 'Liter',
    'ml': 'Milliliter',
    'pcs': 'Pieces',
    'ctn': 'Carton',
    'crate': 'Crate',
    'doz': 'Dozen',
    'pun': 'Puncheon (200kg)',
    'barrel': 'Barrel',
    'olive': 'Olive (0.5kg)',
    'paint_rubber': 'Paint Rubber (25kg)',
    'boli': 'Boli (3kg bundle)',
    'tuber': 'Tuber (for yam/cassava)',
    ' bunch': 'Bunch (for plantain/banana)',
    'head': 'Head (for lettuce/cabbage)',
    'cup': 'Cup (250ml)',
    'sachet': 'Sachet (varies by product)'
}


# Inventory categories
INVENTORY_CATEGORIES = [
    'Produce',
    'Meat & Poultry',
    'Seafood',
    'Dairy',
    'Dry Goods',
    'Beverages',
    'Frozen Foods',
    'Condiments & Sauces',
    'Spices & Herbs',
    'Bakery',
    'Oils & Fats',
    'Canned Goods',
    'Paper Goods',
    'Cleaning Supplies',
    'Packaging',
    'Other'
]


# Storage locations
STORAGE_LOCATIONS = [
    'Dry Storage',
    'Cold Room (Chiller)',
    'Freezer',
    'Walk-in Cooler',
    'Pantry',
    'Kitchen Line',
    'Bar',
    'Bakery Storage'
]


# Adjustment reason codes
ADJUSTMENT_REASONS = [
    'Spoilage',
    'Theft/Loss',
    'Breakage',
    'Spillage',
    'Return to Supplier',
    'Damaged Goods',
    'Expired Items',
    'Inventory Count Adjustment',
    'Transfer to Branch',
    'Transfer from Branch',
    'Sample/Tasting',
    'Staff Meal',
    'Other'
]


# Tax configuration helper
def calculate_ghana_tax(amount):
    """Calculate total Ghanaian taxes (VAT + NHIL + GetFund + COVID Levy)"""
    return {
        'subtotal': amount,
        'vat': amount * Config.VAT_RATE,
        'nhil': amount * Config.NHIL_RATE,
        'getfund': amount * Config.GETFUND_RATE,
        'covid_levy': amount * Config.COVID_LEVY_RATE,
        'total': amount * (1 + Config.TOTAL_TAX_RATE)
    }


def format_ghs(amount):
    """Format amount as Ghana Cedis"""
    return f"₵{amount:,.2f}"
