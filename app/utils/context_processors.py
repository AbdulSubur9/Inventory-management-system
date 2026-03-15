"""
Context processors for the application
"""
from flask import session
from flask_login import current_user
from app.models import db, Alert, InventoryItem


def inject_config():
    """Inject configuration variables into template context"""
    from flask import current_app
    return {
        'app_name': 'Ghana Restaurant Inventory',
        'currency': 'GHS',
        'currency_symbol': '₵',
        'vat_rate': current_app.config.get('VAT_RATE', 0.15),
        'total_tax_rate': current_app.config.get('TOTAL_TAX_RATE', 0.205),
    }


def inject_unread_alerts():
    """Inject unread alerts count into template context"""
    try:
        if current_user.is_authenticated:
            alerts_count = Alert.query.filter(
                Alert.is_read == False,
                Alert.is_dismissed == False
            ).count()
            
            # Get low stock and expiry alerts
            from app.models import InventoryItem
            from datetime import datetime, timedelta
            
            low_stock_count = InventoryItem.query.filter(
                InventoryItem.current_quantity <= InventoryItem.reorder_level,
                InventoryItem.is_active == True,
                InventoryItem.is_tracked == True
            ).count()
            
            near_expiry_count = InventoryItem.query.filter(
                InventoryItem.is_perishable == True,
                InventoryItem.expiry_date != None,
                InventoryItem.expiry_date <= datetime.utcnow().date() + timedelta(days=7),
                InventoryItem.expiry_date >= datetime.utcnow().date(),
                InventoryItem.is_active == True
            ).count()
            
            return {
                'unread_alerts_count': alerts_count,
                'low_stock_count': low_stock_count,
                'near_expiry_count': near_expiry_count,
                'total_notifications': alerts_count + low_stock_count + near_expiry_count
            }
    except:
        pass
    
    return {
        'unread_alerts_count': 0,
        'low_stock_count': 0,
        'near_expiry_count': 0,
        'total_notifications': 0
    }


def inject_categories():
    """Inject inventory categories into template context"""
    from config import INVENTORY_CATEGORIES
    return {'categories': INVENTORY_CATEGORIES}


def inject_storage_locations():
    """Inject storage locations into template context"""
    from config import STORAGE_LOCATIONS
    return {'storage_locations': STORAGE_LOCATIONS}


def inject_ghana_units():
    """Inject Ghanaian units of measurement"""
    from config import GHANAIAN_UNITS
    return {'ghana_units': GHANAIAN_UNITS}


def inject_adjustment_reasons():
    """Inject adjustment reasons"""
    from config import ADJUSTMENT_REASONS
    return {'adjustment_reasons': ADJUSTMENT_REASONS}
