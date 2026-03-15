"""
Main routes - Dashboard and home pages
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func
from datetime import datetime, timedelta
from app.models import db, InventoryItem, Transaction, Alert, PurchaseOrder, Supplier, Category

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Landing page"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    
    # Get date range for today's stats
    today = datetime.utcnow().date()
    start_of_day = datetime.combine(today, datetime.min.time())
    end_of_day = datetime.combine(today, datetime.max.time())
    
    # Calculate inventory statistics
    total_items = InventoryItem.query.filter_by(is_active=True).count()
    
    # Total inventory value
    total_value = db.session.query(
        func.sum(InventoryItem.current_quantity * InventoryItem.unit_price)
    ).filter(
        InventoryItem.is_active == True
    ).scalar() or 0
    
    # Low stock items
    low_stock_items = InventoryItem.query.filter(
        InventoryItem.current_quantity <= InventoryItem.reorder_level,
        InventoryItem.is_active == True,
        InventoryItem.is_tracked == True
    ).all()
    low_stock_count = len(low_stock_items)
    
    # Near expiry items (within 7 days)
    near_expiry_items = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date <= today + timedelta(days=7),
        InventoryItem.expiry_date >= today,
        InventoryItem.is_active == True
    ).all()
    near_expiry_count = len(near_expiry_items)
    
    # Expired items
    expired_count = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date < today,
        InventoryItem.is_active == True
    ).count()
    
    # Today's transactions
    today_transactions = Transaction.query.filter(
        Transaction.created_at >= start_of_day,
        Transaction.created_at <= end_of_day
    ).order_by(Transaction.created_at.desc()).limit(10).all()
    
    # Recent alerts
    recent_alerts = Alert.query.filter(
        Alert.is_dismissed == False
    ).order_by(Alert.created_at.desc()).limit(5).all()
    
    # Pending purchase orders
    pending_pos = PurchaseOrder.query.filter(
        PurchaseOrder.status.in_(['draft', 'sent', 'confirmed'])
    ).order_by(PurchaseOrder.order_date.desc()).limit(5).all()
    
    # Inventory by category (for chart)
    category_data = db.session.query(
        Category.name,
        func.sum(InventoryItem.current_quantity * InventoryItem.unit_price)
    ).join(InventoryItem, Category.id == InventoryItem.category_id).filter(
        InventoryItem.is_active == True
    ).group_by(Category.name).all()
    
    # Calculate statistics
    out_of_stock_count = InventoryItem.query.filter(
        InventoryItem.current_quantity <= 0,
        InventoryItem.is_active == True,
        InventoryItem.is_tracked == True
    ).count()
    
    # Weekly usage trend (last 7 days)
    week_start = today - timedelta(days=6)
    weekly_usage = db.session.query(
        func.date(Transaction.created_at).label('date'),
        func.sum(func.abs(Transaction.quantity) * Transaction.unit_price).label('total')
    ).filter(
        Transaction.transaction_type.in_(['usage', 'waste']),
        Transaction.created_at >= datetime.combine(week_start, datetime.min.time())
    ).group_by(func.date(Transaction.created_at)).all()
    
    return render_template(
        'main/dashboard.html',
        total_items=total_items,
        total_value=total_value,
        low_stock_count=low_stock_count,
        near_expiry_count=near_expiry_count,
        expired_count=expired_count,
        out_of_stock_count=out_of_stock_count,
        today_transactions=today_transactions,
        recent_alerts=recent_alerts,
        pending_pos=pending_pos,
        category_data=category_data,
        weekly_usage=weekly_usage,
        low_stock_items=low_stock_items[:5],
        near_expiry_items=near_expiry_items[:5]
    )


@main_bp.route('/alerts')
@login_required
def alerts():
    """Alerts page"""
    # Get all alerts
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    alerts_query = Alert.query.filter(
        Alert.is_dismissed == False
    ).order_by(Alert.created_at.desc())
    
    alerts = alerts_query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Mark all as read
    unread_alerts = Alert.query.filter(
        Alert.is_read == False,
        Alert.is_dismissed == False
    ).all()
    
    for alert in unread_alerts:
        alert.is_read = True
        alert.read_at = datetime.utcnow()
    
    db.session.commit()
    
    return render_template('main/alerts.html', alerts=alerts)


@main_bp.route('/alerts/<int:alert_id>/dismiss', methods=['POST'])
@login_required
def dismiss_alert(alert_id):
    """Dismiss an alert"""
    alert = Alert.query.get_or_404(alert_id)
    alert.is_dismissed = True
    db.session.commit()
    flash('Alert dismissed.', 'success')
    return redirect(url_for('main.alerts'))


@main_bp.route('/alerts/dismiss-all', methods=['POST'])
@login_required
def dismiss_all_alerts():
    """Dismiss all alerts"""
    Alert.query.filter(
        Alert.is_dismissed == False
    ).update({'is_dismissed': True})
    db.session.commit()
    flash('All alerts dismissed.', 'success')
    return redirect(url_for('main.alerts'))


@main_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Settings page"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        # Handle settings update
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('main.settings'))
    
    return render_template('main/settings.html')


@main_bp.route('/help')
@login_required
def help():
    """Help/Documentation page"""
    return render_template('main/help.html')
