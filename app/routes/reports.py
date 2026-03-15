"""
Reports and analytics routes
"""

from flask import Blueprint, render_template, request, send_file, jsonify
from flask_login import login_required
from sqlalchemy import func, and_, or_
from datetime import datetime, timedelta, date
from io import BytesIO
import csv

from app.models import db, InventoryItem, Transaction, PurchaseOrder, Recipe, RecipeUsage, Category, StockAdjustment, Supplier

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    """Reports dashboard"""
    return render_template('reports/index.html')


@reports_bp.route('/inventory-valuation')
@login_required
def inventory_valuation():
    """Inventory valuation report"""
    # Get all active inventory items
    items = InventoryItem.query.filter(
        InventoryItem.is_active == True
    ).order_by(InventoryItem.category_id, InventoryItem.name).all()
    
    # Calculate totals by category
    category_totals = db.session.query(
        Category.name,
        func.sum(InventoryItem.current_quantity * InventoryItem.unit_price).label('total_value'),
        func.sum(InventoryItem.current_quantity).label('total_quantity'),
        func.count(InventoryItem.id).label('item_count')
    ).join(Category).filter(
        InventoryItem.is_active == True
    ).group_by(Category.name).all()
    
    # Grand total
    total_value = sum(item.total_value for item in items)
    total_items = len(items)
    
    return render_template(
        'reports/inventory_valuation.html',
        items=items,
        category_totals=category_totals,
        total_value=total_value,
        total_items=total_items
    )


@reports_bp.route('/low-stock')
@login_required
def low_stock():
    """Low stock report"""
    items = InventoryItem.query.filter(
        InventoryItem.current_quantity <= InventoryItem.reorder_level,
        InventoryItem.is_active == True,
        InventoryItem.is_tracked == True
    ).order_by(InventoryItem.current_quantity / InventoryItem.reorder_level).all()
    
    return render_template('reports/low_stock.html', items=items)


@reports_bp.route('/expiry')
@login_required
def expiry():
    """Expiry report"""
    today = datetime.utcnow().date()
    
    # Expired items
    expired = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date < today,
        InventoryItem.is_active == True,
        InventoryItem.current_quantity > 0
    ).order_by(InventoryItem.expiry_date).all()
    
    # Near expiry (within 7 days)
    near_expiry = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date >= today,
        InventoryItem.expiry_date <= today + timedelta(days=7),
        InventoryItem.is_active == True,
        InventoryItem.current_quantity > 0
    ).order_by(InventoryItem.expiry_date).all()
    
    # Upcoming expiry (within 30 days)
    upcoming = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date > today + timedelta(days=7),
        InventoryItem.expiry_date <= today + timedelta(days=30),
        InventoryItem.is_active == True,
        InventoryItem.current_quantity > 0
    ).order_by(InventoryItem.expiry_date).all()
    
    return render_template(
        'reports/expiry.html',
        expired=expired,
        near_expiry=near_expiry,
        upcoming=upcoming
    )


@reports_bp.route('/usage')
@login_required
def usage():
    """Usage report"""
    # Get date range
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    if not date_from:
        date_from = (datetime.utcnow() - timedelta(days=30)).date()
    else:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
    
    if not date_to:
        date_to = datetime.utcnow().date()
    else:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    # Get transactions by type
    transactions = Transaction.query.filter(
        Transaction.transaction_type.in_(['usage', 'waste']),
        func.date(Transaction.created_at) >= date_from,
        func.date(Transaction.created_at) <= date_to
    ).order_by(Transaction.created_at.desc()).all()
    
    # Group by item
    usage_by_item = {}
    for t in transactions:
        if t.item_id not in usage_by_item:
            usage_by_item[t.item_id] = {
                'item': t.item,
                'quantity': 0,
                'value': 0
            }
        usage_by_item[t.item_id]['quantity'] += abs(t.quantity)
        usage_by_item[t.item_id]['value'] += abs(t.quantity) * float(t.unit_price or 0)
    
    # Sort by value
    sorted_usage = sorted(usage_by_item.values(), key=lambda x: x['value'], reverse=True)
    
    total_value = sum(u['value'] for u in sorted_usage)
    total_quantity = sum(u['quantity'] for u in sorted_usage)
    
    return render_template(
        'reports/usage.html',
        usage_data=sorted_usage,
        date_from=date_from,
        date_to=date_to,
        total_value=total_value,
        total_quantity=total_quantity
    )


@reports_bp.route('/waste')
@login_required
def waste():
    """Waste report"""
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    if not date_from:
        date_from = (datetime.utcnow() - timedelta(days=30)).date()
    else:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
    
    if not date_to:
        date_to = datetime.utcnow().date()
    else:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    # Get waste transactions
    transactions = Transaction.query.filter(
        Transaction.transaction_type == 'waste',
        func.date(Transaction.created_at) >= date_from,
        func.date(Transaction.created_at) <= date_to
    ).order_by(Transaction.created_at.desc()).all()
    
    # Get adjustments with waste reason
    adjustments = StockAdjustment.query.filter(
        StockAdjustment.reason.in_(['Spoilage', 'Expired Items', 'Damaged Goods']),
        func.date(StockAdjustment.created_at) >= date_from,
        func.date(StockAdjustment.created_at) <= date_to
    ).order_by(StockAdjustment.created_at.desc()).all()
    
    # Calculate totals
    total_waste_value = sum(
        abs(t.quantity) * float(t.unit_price or 0) for t in transactions
    )
    
    return render_template(
        'reports/waste.html',
        transactions=transactions,
        adjustments=adjustments,
        date_from=date_from,
        date_to=date_to,
        total_waste_value=total_waste_value
    )


@reports_bp.route('/purchases')
@login_required
def purchases():
    """Purchase report"""
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    supplier_id = request.args.get('supplier_id', type=int)
    
    if not date_from:
        date_from = (datetime.utcnow() - timedelta(days=30)).date()
    else:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
    
    if not date_to:
        date_to = datetime.utcnow().date()
    else:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    query = PurchaseOrder.query.filter(
        PurchaseOrder.status == 'received',
        PurchaseOrder.received_date >= date_from,
        PurchaseOrder.received_date <= date_to
    )
    
    if supplier_id:
        query = query.filter(PurchaseOrder.supplier_id == supplier_id)
    
    orders = query.order_by(PurchaseOrder.received_date.desc()).all()
    
    # Calculate totals by supplier
    supplier_totals = {}
    for order in orders:
        supplier_name = order.supplier.name
        if supplier_name not in supplier_totals:
            supplier_totals[supplier_name] = {'orders': 0, 'total': 0}
        supplier_totals[supplier_name]['orders'] += 1
        supplier_totals[supplier_name]['total'] += float(order.total_amount or 0)
    
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    
    total_value = sum(float(o.total_amount or 0) for o in orders)
    
    return render_template(
        'reports/purchases.html',
        orders=orders,
        supplier_totals=supplier_totals,
        date_from=date_from,
        date_to=date_to,
        total_value=total_value,
        suppliers=suppliers,
        selected_supplier=supplier_id
    )


@reports_bp.route('/recipe-costing')
@login_required
def recipe_costing():
    """Recipe costing report"""
    recipes = Recipe.query.filter(
        Recipe.is_active == True
    ).order_by(Recipe.name).all()
    
    return render_template('reports/recipe_costing.html', recipes=recipes)


@reports_bp.route('/supplier-performance')
@login_required
def supplier_performance():
    """Supplier performance report"""
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    
    supplier_data = []
    
    for supplier in suppliers:
        # Get total orders
        total_orders = PurchaseOrder.query.filter_by(supplier_id=supplier.id).count()
        
        # Get total value
        total_value = db.session.query(
            func.sum(PurchaseOrder.total_amount)
        ).filter(
            PurchaseOrder.supplier_id == supplier.id,
            PurchaseOrder.status == 'received'
        ).scalar() or 0
        
        # Get total items received
        total_items = db.session.query(
            func.sum(PurchaseOrderItem.received_quantity)
        ).join(PurchaseOrder).filter(
            PurchaseOrder.supplier_id == supplier.id,
            PurchaseOrder.status == 'received'
        ).scalar() or 0
        
        supplier_data.append({
            'supplier': supplier,
            'total_orders': total_orders,
            'total_value': total_value,
            'total_items': total_items,
            'rating': supplier.rating
        })
    
    # Sort by total value
    supplier_data.sort(key=lambda x: x['total_value'], reverse=True)
    
    return render_template('reports/supplier_performance.html', supplier_data=supplier_data)


@reports_bp.route('/export/<report_type>')
@login_required
def export_report(report_type):
    """Export report as CSV"""
    from flask import make_response
    
    # Generate filename
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'{report_type}_{timestamp}.csv'
    
    # Create CSV
    output = BytesIO()
    writer = csv.writer(output)
    
    if report_type == 'inventory':
        writer.writerow(['Code', 'Name', 'Category', 'Quantity', 'Unit', 'Unit Price', 'Total Value', 'Location'])
        
        items = InventoryItem.query.filter_by(is_active=True).all()
        for item in items:
            writer.writerow([
                item.code,
                item.name,
                item.category.name if item.category else '',
                item.current_quantity,
                item.unit.abbreviation if item.unit else '',
                float(item.unit_price or 0),
                item.total_value,
                item.storage_location.name if item.storage_location else ''
            ])
    
    elif report_type == 'low_stock':
        writer.writerow(['Code', 'Name', 'Current Qty', 'Reorder Level', 'Unit', 'Preferred Supplier'])
        
        items = InventoryItem.query.filter(
            InventoryItem.current_quantity <= InventoryItem.reorder_level,
            InventoryItem.is_active == True
        ).all()
        
        for item in items:
            writer.writerow([
                item.code,
                item.name,
                item.current_quantity,
                item.reorder_level,
                item.unit.abbreviation if item.unit else '',
                item.preferred_supplier.name if item.preferred_supplier else ''
            ])
    
    elif report_type == 'usage':
        writer.writerow(['Item', 'Quantity Used', 'Value'])
        
        transactions = Transaction.query.filter(
            Transaction.transaction_type.in_(['usage', 'waste'])
        ).all()
        
        usage_by_item = {}
        for t in transactions:
            if t.item_id not in usage_by_item:
                usage_by_item[t.item_id] = {'name': t.item.name, 'qty': 0, 'val': 0}
            usage_by_item[t.item_id]['qty'] += abs(t.quantity)
            usage_by_item[t.item_id]['val'] += abs(t.quantity) * float(t.unit_price or 0)
        
        for data in usage_by_item.values():
            writer.writerow([data['name'], data['qty'], data['val']])
    
    # Return file
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    response.headers['Content-type'] = 'text/csv'
    
    return response
