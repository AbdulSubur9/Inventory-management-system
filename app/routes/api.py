"""
API routes for RESTful endpoints
"""

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from sqlalchemy import or_, and_
from datetime import datetime, timedelta
from app.models import db, InventoryItem, Transaction, Supplier, PurchaseOrder, Alert, Recipe
from config import calculate_ghana_tax
from flask_limiter import Limiter

api_bp = Blueprint('api', __name__)
limiter = Limiter()


@api_bp.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})


# ==================== Inventory Items API ====================

@api_bp.route('/items', methods=['GET'])
@login_required
@limiter.limit("50 per minute")
def get_items():
    """Get all inventory items"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    category_id = request.args.get('category_id', type=int)
    
    query = InventoryItem.query.filter(InventoryItem.is_active == True)
    
    if search:
        query = query.filter(
            or_(
                InventoryItem.name.ilike(f'%{search}%'),
                InventoryItem.code.ilike(f'%{search}%'),
                InventoryItem.barcode.ilike(f'%{search}%')
            )
        )
    
    if category_id:
        query = query.filter(InventoryItem.category_id == category_id)
    
    items = query.order_by(InventoryItem.name).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'items': [{
            'id': item.id,
            'name': item.name,
            'code': item.code,
            'barcode': item.barcode,
            'category': item.category.name if item.category else None,
            'quantity': item.current_quantity,
            'unit': item.unit.abbreviation if item.unit else None,
            'unit_price': float(item.unit_price or 0),
            'total_value': item.total_value,
            'reorder_level': item.reorder_level,
            'is_low_stock': item.is_low_stock,
            'is_near_expiry': item.is_near_expiry,
            'is_expired': item.is_expired,
            'expiry_date': item.expiry_date.isoformat() if item.expiry_date else None,
            'storage_location': item.storage_location.name if item.storage_location else None
        } for item in items.items],
        'total': items.total,
        'pages': items.pages,
        'current_page': items.page
    })


@api_bp.route('/items/<int:item_id>', methods=['GET'])
@login_required
def get_item(item_id):
    """Get single inventory item"""
    item = InventoryItem.query.get_or_404(item_id)
    
    return jsonify({
        'id': item.id,
        'name': item.name,
        'code': item.code,
        'barcode': item.barcode,
        'description': item.description,
        'category': item.category.name if item.category else None,
        'category_id': item.category_id,
        'quantity': item.current_quantity,
        'unit': item.unit.abbreviation if item.unit else None,
        'unit_id': item.unit_id,
        'unit_price': float(item.unit_price or 0),
        'selling_price': float(item.selling_price or 0),
        'total_value': item.total_value,
        'reorder_level': item.reorder_level,
        'maximum_level': item.maximum_level,
        'is_low_stock': item.is_low_stock,
        'is_near_expiry': item.is_near_expiry,
        'is_expired': item.is_expired,
        'expiry_date': item.expiry_date.isoformat() if item.expiry_date else None,
        'batch_number': item.batch_number,
        'lot_number': item.lot_number,
        'storage_location': item.storage_location.name if item.storage_location else None,
        'preferred_supplier': item.preferred_supplier.name if item.preferred_supplier else None,
        'is_tracked': item.is_tracked,
        'is_perishable': item.is_perishable
    })


@api_bp.route('/items', methods=['POST'])
@login_required
def create_item():
    """Create new inventory item"""
    if not current_user.can_edit():
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    # Check if code already exists
    if data.get('code'):
        existing = InventoryItem.query.filter_by(code=data['code']).first()
        if existing:
            return jsonify({'error': 'Item code already exists'}), 400
    
    item = InventoryItem(
        name=data['name'],
        code=data.get('code'),
        barcode=data.get('barcode'),
        description=data.get('description'),
        category_id=data.get('category_id'),
        unit_id=data.get('unit_id'),
        storage_location_id=data.get('storage_location_id'),
        current_quantity=data.get('quantity', 0),
        reorder_level=data.get('reorder_level', 0),
        maximum_level=data.get('maximum_level', 0),
        unit_price=data.get('unit_price', 0),
        selling_price=data.get('selling_price', 0),
        is_tracked=data.get('is_tracked', True),
        is_perishable=data.get('is_perishable', False),
        preferred_supplier_id=data.get('preferred_supplier_id')
    )
    
    db.session.add(item)
    db.session.commit()
    
    return jsonify({
        'message': 'Item created successfully',
        'item_id': item.id
    }), 201


@api_bp.route('/items/<int:item_id>', methods=['PUT'])
@login_required
def update_item(item_id):
    """Update inventory item"""
    if not current_user.can_edit():
        return jsonify({'error': 'Permission denied'}), 403
    
    item = InventoryItem.query.get_or_404(item_id)
    data = request.get_json()
    
    # Update fields
    if 'name' in data:
        item.name = data['name']
    if 'code' in data:
        item.code = data['code']
    if 'barcode' in data:
        item.barcode = data['barcode']
    if 'description' in data:
        item.description = data['description']
    if 'category_id' in data:
        item.category_id = data['category_id']
    if 'unit_id' in data:
        item.unit_id = data['unit_id']
    if 'storage_location_id' in data:
        item.storage_location_id = data['storage_location_id']
    if 'reorder_level' in data:
        item.reorder_level = data['reorder_level']
    if 'maximum_level' in data:
        item.maximum_level = data['maximum_level']
    if 'unit_price' in data:
        item.unit_price = data['unit_price']
    if 'selling_price' in data:
        item.selling_price = data['selling_price']
    if 'preferred_supplier_id' in data:
        item.preferred_supplier_id = data['preferred_supplier_id']
    if 'is_tracked' in data:
        item.is_tracked = data['is_tracked']
    if 'is_perishable' in data:
        item.is_perishable = data['is_perishable']
    
    db.session.commit()
    
    return jsonify({'message': 'Item updated successfully'})


@api_bp.route('/items/<int:item_id>', methods=['DELETE'])
@login_required
def delete_item(item_id):
    """Delete inventory item"""
    if not current_user.can_delete():
        return jsonify({'error': 'Permission denied'}), 403
    
    item = InventoryItem.query.get_or_404(item_id)
    item.is_active = False
    db.session.commit()
    
    return jsonify({'message': 'Item deleted successfully'})


# ==================== Transactions API ====================

@api_bp.route('/transactions', methods=['GET'])
@login_required
def get_transactions():
    """Get inventory transactions"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    item_id = request.args.get('item_id', type=int)
    transaction_type = request.args.get('type')
    
    query = Transaction.query
    
    if item_id:
        query = query.filter(Transaction.item_id == item_id)
    
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    
    transactions = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'transactions': [{
            'id': t.id,
            'item_name': t.item.name,
            'type': t.transaction_type,
            'quantity': t.quantity,
            'unit_price': float(t.unit_price or 0),
            'total_amount': float(t.total_amount or 0),
            'reference': t.reference_number,
            'created_at': t.created_at.isoformat()
        } for t in transactions.items],
        'total': transactions.total,
        'pages': transactions.pages,
        'current_page': transactions.page
    })


@api_bp.route('/transactions', methods=['POST'])
@login_required
def create_transaction():
    """Create inventory transaction"""
    data = request.get_json()
    
    item = InventoryItem.query.get_or_404(data['item_id'])
    
    quantity = float(data['quantity'])
    transaction_type = data['type']
    
    # Validate quantity based on type
    if transaction_type in ['usage', 'waste', 'transfer_out']:
        if quantity > item.current_quantity:
            return jsonify({'error': 'Insufficient stock'}), 400
    
    # Update inventory
    if transaction_type in ['purchase', 'transfer_in', 'start']:
        item.current_quantity += quantity
    else:
        item.current_quantity -= quantity
    
    # Create transaction
    transaction = Transaction(
        item_id=data['item_id'],
        transaction_type=transaction_type,
        quantity=quantity,
        unit_price=data.get('unit_price', item.unit_price),
        total_amount=quantity * float(data.get('unit_price', item.unit_price or 0)),
        batch_number=data.get('batch_number'),
        lot_number=data.get('lot_number'),
        reference_number=data.get('reference'),
        notes=data.get('notes'),
        performed_by=current_user.id
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return jsonify({
        'message': 'Transaction created successfully',
        'transaction_id': transaction.id
    }), 201


# ==================== Alerts API ====================

@api_bp.route('/alerts', methods=['GET'])
@login_required
def get_alerts():
    """Get current alerts"""
    # Get low stock alerts
    low_stock = InventoryItem.query.filter(
        InventoryItem.current_quantity <= InventoryItem.reorder_level,
        InventoryItem.is_active == True,
        InventoryItem.is_tracked == True
    ).all()
    
    # Get near expiry alerts
    today = datetime.utcnow().date()
    near_expiry = InventoryItem.query.filter(
        InventoryItem.is_perishable == True,
        InventoryItem.expiry_date != None,
        InventoryItem.expiry_date <= today + timedelta(days=7),
        InventoryItem.expiry_date >= today,
        InventoryItem.is_active == True
    ).all()
    
    alerts = []
    
    for item in low_stock:
        alerts.append({
            'type': 'low_stock',
            'item_id': item.id,
            'item_name': item.name,
            'current_quantity': item.current_quantity,
            'reorder_level': item.reorder_level,
            'unit': item.unit.abbreviation if item.unit else None,
            'message': f'Low stock: {item.current_quantity} (reorder at {item.reorder_level})',
            'severity': 'critical' if item.current_quantity <= 0 else 'warning'
        })
    
    for item in near_expiry:
        alerts.append({
            'type': 'expiry_warning',
            'item_id': item.id,
            'item_name': item.name,
            'expiry_date': item.expiry_date.isoformat(),
            'current_quantity': item.current_quantity,
            'unit': item.unit.abbreviation if item.unit else None,
            'message': f'Expires on {item.expiry_date}',
            'severity': 'warning'
        })
    
    return jsonify({'alerts': alerts, 'total': len(alerts)})


@api_bp.route('/alerts/<int:item_id>/dismiss', methods=['POST'])
@login_required
def dismiss_alert(item_id):
    """Dismiss alert for an item"""
    # This would create/update an Alert record
    return jsonify({'message': 'Alert dismissed'})


# ==================== Reports API ====================

@api_bp.route('/reports/inventory-value', methods=['GET'])
@login_required
def get_inventory_value():
    """Get total inventory value"""
    total_value = db.session.query(
        db.func.sum(InventoryItem.current_quantity * InventoryItem.unit_price)
    ).filter(InventoryItem.is_active == True).scalar() or 0
    
    item_count = InventoryItem.query.filter_by(is_active=True).count()
    
    return jsonify({
        'total_value': float(total_value),
        'item_count': item_count,
        'currency': 'GHS'
    })


@api_bp.route('/reports/<report_type>', methods=['GET'])
@login_required
def get_report(report_type):
    """Generate various reports"""
    if report_type == 'low-stock':
        items = InventoryItem.query.filter(
            InventoryItem.current_quantity <= InventoryItem.reorder_level,
            InventoryItem.is_active == True
        ).all()
        
        return jsonify({
            'items': [{
                'id': item.id,
                'name': item.name,
                'current_quantity': item.current_quantity,
                'reorder_level': item.reorder_level,
                'unit': item.unit.abbreviation if item.unit else None
            } for item in items],
            'count': len(items)
        })
    
    elif report_type == 'usage':
        days = request.args.get('days', 30, type=int)
        start_date = datetime.utcnow() - timedelta(days=days)
        
        usage = db.session.query(
            Transaction.item_id,
            db.func.sum(db.func.abs(Transaction.quantity)).label('total_quantity'),
            db.func.sum(db.func.abs(Transaction.quantity) * Transaction.unit_price).label('total_value')
        ).filter(
            Transaction.transaction_type.in_(['usage', 'waste']),
            Transaction.created_at >= start_date
        ).group_by(Transaction.item_id).all()
        
        return jsonify({
            'usage': [{
                'item_id': u.item_id,
                'item_name': InventoryItem.query.get(u.item_id).name if InventoryItem.query.get(u.item_id) else 'Unknown',
                'total_quantity': float(u.total_quantity),
                'total_value': float(u.total_value)
            } for u in usage]
        })
    
    return jsonify({'error': 'Unknown report type'}), 400


# ==================== Suppliers API ====================

@api_bp.route('/suppliers', methods=['GET'])
@login_required
def get_suppliers():
    """Get all suppliers"""
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    
    return jsonify({
        'suppliers': [{
            'id': s.id,
            'name': s.name,
            'code': s.code,
            'contact_person': s.contact_person,
            'email': s.email,
            'phone': s.phone,
            'city': s.city,
            'region': s.region,
            'rating': s.rating,
            'payment_terms': s.payment_terms
        } for s in suppliers]
    })


@api_bp.route('/suppliers/<int:supplier_id>', methods=['GET'])
@login_required
def get_supplier(supplier_id):
    """Get single supplier"""
    supplier = Supplier.query.get_or_404(supplier_id)
    
    return jsonify({
        'id': supplier.id,
        'name': supplier.name,
        'code': supplier.code,
        'contact_person': supplier.contact_person,
        'email': supplier.email,
        'phone': supplier.phone,
        'address': supplier.address,
        'city': supplier.city,
        'region': supplier.region,
        'payment_terms': supplier.payment_terms,
        'rating': supplier.rating,
        'tax_id': supplier.tax_id,
        'bank_name': supplier.bank_name,
        'bank_account': supplier.bank_account,
        'momo_number': supplier.momo_number
    })
