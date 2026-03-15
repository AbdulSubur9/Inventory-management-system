"""
Template filters for the application
"""
from datetime import datetime
from flask import current_app


def format_ghs(amount):
    """Format amount as Ghana Cedis"""
    if amount is None:
        return "₵0.00"
    return f"₵{float(amount):,.2f}"


def format_date(date, format='%Y-%m-%d'):
    """Format date"""
    if date is None:
        return ''
    if isinstance(date, str):
        return date
    return date.strftime(format)


def format_datetime(dt, format='%Y-%m-%d %H:%M'):
    """Format datetime"""
    if dt is None:
        return ''
    if isinstance(dt, str):
        return dt
    return dt.strftime(format)


def format_quantity(qty, unit=''):
    """Format quantity with unit"""
    if qty is None:
        return f"0 {unit}" if unit else "0"
    
    # Format to 2 decimal places if not whole number
    if qty != int(qty):
        return f"{float(qty):.2f} {unit}" if unit else f"{float(qty):.2f}"
    return f"{int(qty)} {unit}" if unit else f"{int(qty)}"


def format_percentage(value, decimals=1):
    """Format number as percentage"""
    if value is None:
        return "0%"
    return f"{float(value):.{decimals}f}%"


def format_number(value, decimals=2):
    """Format number with thousand separators"""
    if value is None:
        return "0"
    return f"{float(value):,.{decimals}f}"


def get_status_badge_class(status):
    """Get badge class for status"""
    status_classes = {
        'active': 'bg-success',
        'inactive': 'bg-secondary',
        'low_stock': 'bg-warning',
        'out_of_stock': 'bg-danger',
        'expired': 'bg-danger',
        'near_expiry': 'bg-warning',
        'pending': 'bg-info',
        'completed': 'bg-success',
        'cancelled': 'bg-secondary',
        'draft': 'bg-secondary',
        'sent': 'bg-info',
        'confirmed': 'bg-primary',
        'received': 'bg-success',
        'partial': 'bg-warning',
    }
    return status_classes.get(status.lower(), 'bg-secondary')


def time_ago(dt):
    """Return human-readable time ago string"""
    if dt is None:
        return ''
    
    now = datetime.utcnow()
    diff = now - dt
    
    seconds = diff.total_seconds()
    if seconds < 60:
        return 'just now'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    else:
        return dt.strftime('%Y-%m-%d')
