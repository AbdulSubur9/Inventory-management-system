"""
Inventory management routes
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_, and_
from datetime import datetime, timedelta
from app.models import db, InventoryItem, Category, StorageLocation, UnitOfMeasurement, Supplier, Transaction, StockAdjustment, TransactionType
from config import INVENTORY_CATEGORIES, STORAGE_LOCATIONS
from config import GHANAIAN_UNITS

inventory_bp = Blueprint('inventory', __name__)


@inventory_bp.route('/')
@login_required
def index():
    """Inventory list page"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # Get filter parameters
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    location = request.args.get('location', '')
    status = request.args.get('status', '')
    low_stock = request.args.get('low_stock', '')
    near_expiry = request.args.get('near_expiry', '')
    
    # Build query
    query = InventoryItem.query.filter(InventoryItem.is_active == True)
    
    # Apply filters
    if search:
        query = query.filter(
            or_(
                InventoryItem.name.ilike(f'%{search}%'),
                InventoryItem.code.ilike(f'%{search}%'),
                InventoryItem.barcode.ilike(f'%{search}%')
            )
        )
    
    if category:
        query = query.filter(InventoryItem.category_id == category)
    
    if location:
        query = query.filter(InventoryItem.storage_location_id == location)
    
    if status == 'out_of_stock':
        query = query.filter(InventoryItem.current_quantity <= 0)
    elif status == 'low_stock':
        query = query.filter(
            and_(
                InventoryItem.current_quantity > 0,
                InventoryItem.current_quantity <= InventoryItem.reorder_level
            )
        )
    
    if low_stock:
        query = query.filter(InventoryItem.current_quantity <= InventoryItem.reorder_level)
    
    if near_expiry:
        today = datetime.utcnow().date()
        query = query.filter(
            and_(
                InventoryItem.is_perishable == True,
                InventoryItem.expiry_date != None,
                InventoryItem.expiry_date <= today + timedelta(days=7),
                InventoryItem.expiry_date >= today
            )
        )
    
    # Order by name
    query = query.order_by(InventoryItem.name)
    
    # Paginate
    items = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get categories and locations for filter dropdowns
    categories = Category.query.filter_by(is_active=True).all()
    locations = StorageLocation.query.filter_by(is_active=True).all()
    
    return render_template(
        'inventory/index.html',
        items=items,
        categories=categories,
        locations=locations,
        search=search,
        selected_category=category,
        selected_location=location,
        selected_status=status,
        show_low_stock=low_stock,
        show_near_expiry=near_expiry
    )


@inventory_bp.route('/<int:item_id>')
@login_required
def view(item_id):
    """View item details"""
    item = InventoryItem.query.get_or_404(item_id)
    
    # Get recent transactions
    recent_transactions = Transaction.query.filter_by(
        item_id=item_id
    ).order_by(Transaction.created_at.desc()).limit(20).all()
    
    # Get stock adjustments
    adjustments = StockAdjustment.query.filter_by(
        item_id=item_id
    ).order_by(StockAdjustment.created_at.desc()).limit(10).all()
    
    return render_template(
        'inventory/view.html',
        item=item,
        recent_transactions=recent_transactions,
        adjustments=adjustments
    )


@inventory_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create new inventory item"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        code = request.form.get('code')
        barcode = request.form.get('barcode')
        description = request.form.get('description')
        category_id = request.form.get('category_id', type=int)
        unit_id = request.form.get('unit_id', type=int)
        storage_location_id = request.form.get('storage_location_id', type=int)
        
        # Stock levels
        current_quantity = float(request.form.get('current_quantity', 0))
        reorder_level = float(request.form.get('reorder_level', 0))
        maximum_level = float(request.form.get('maximum_level', 0))
        
        # Pricing
        unit_price = float(request.form.get('unit_price', 0))
        selling_price = float(request.form.get('selling_price', 0))
        
        # Tracking
        expiry_date = request.form.get('expiry_date')
        if expiry_date:
            expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
        
        batch_number = request.form.get('batch_number')
        lot_number = request.form.get('lot_number')
        preferred_supplier_id = request.form.get('preferred_supplier_id', type=int)
        
        # Checkboxes
        is_tracked = request.form.get('is_tracked') == 'on'
        is_perishable = request.form.get('is_perishable') == 'on'
        
        # Check if code already exists
        if code:
            existing = InventoryItem.query.filter_by(code=code).first()
            if existing:
                flash('Item code already exists.', 'danger')
                return redirect(url_for('inventory.create'))
        
        # Create item
        item = InventoryItem(
            name=name,
            code=code,
            barcode=barcode,
            description=description,
            category_id=category_id,
            unit_id=unit_id,
            storage_location_id=storage_location_id,
            current_quantity=current_quantity,
            reorder_level=reorder_level,
            maximum_level=maximum_level,
            unit_price=unit_price,
            selling_price=selling_price,
            expiry_date=expiry_date,
            batch_number=batch_number,
            lot_number=lot_number,
            preferred_supplier_id=preferred_supplier_id,
            is_tracked=is_tracked,
            is_perishable=is_perishable,
            is_active=True
        )
        
        db.session.add(item)
        db.session.commit()
        
        # Create initial transaction if quantity > 0
        if current_quantity > 0:
            transaction = Transaction(
                item_id=item.id,
                transaction_type=TransactionType.START.value,
                quantity=current_quantity,
                unit_price=unit_price,
                total_amount=current_quantity * unit_price,
                batch_number=batch_number,
                lot_number=lot_number,
                expiry_date=expiry_date,
                performed_by=current_user.id
            )
            db.session.add(transaction)
            db.session.commit()
        
        flash(f'Item "{name}" created successfully!', 'success')
        return redirect(url_for('inventory.view', item_id=item.id))
    
    # Get data for dropdowns
    categories = Category.query.filter_by(is_active=True).all()
    locations = StorageLocation.query.filter_by(is_active=True).all()
    units = UnitOfMeasurement.query.filter_by(is_active=True).all()
    suppliers = Supplier.query.filter_by(is_active=True).all()
    
    return render_template(
        'inventory/create.html',
        categories=categories,
        locations=locations,
        units=units,
        suppliers=suppliers,
        inventory_categories=INVENTORY_CATEGORIES,
        storage_locations=STORAGE_LOCATIONS,
        ghana_units=GHANAIAN_UNITS
    )


@inventory_bp.route('/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(item_id):
    """Edit inventory item"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    item = InventoryItem.query.get_or_404(item_id)
    
    if request.method == 'POST':
        # Update item
        item.name = request.form.get('name')
        item.code = request.form.get('code')
        item.barcode = request.form.get('barcode')
        item.description = request.form.get('description')
        item.category_id = request.form.get('category_id', type=int)
        item.unit_id = request.form.get('unit_id', type=int)
        item.storage_location_id = request.form.get('storage_location_id', type=int)
        item.reorder_level = float(request.form.get('reorder_level', 0))
        item.maximum_level = float(request.form.get('maximum_level', 0))
        item.unit_price = float(request.form.get('unit_price', 0))
        item.selling_price = float(request.form.get('selling_price', 0))
        
        expiry_date = request.form.get('expiry_date')
        if expiry_date:
            item.expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
        else:
            item.expiry_date = None
        
        item.batch_number = request.form.get('batch_number')
        item.lot_number = request.form.get('lot_number')
        item.preferred_supplier_id = request.form.get('preferred_supplier_id', type=int)
        item.is_tracked = request.form.get('is_tracked') == 'on'
        item.is_perishable = request.form.get('is_perishable') == 'on'
        
        db.session.commit()
        
        flash(f'Item "{item.name}" updated successfully!', 'success')
        return redirect(url_for('inventory.view', item_id=item.id))
    
    # Get data for dropdowns
    categories = Category.query.filter_by(is_active=True).all()
    locations = StorageLocation.query.filter_by(is_active=True).all()
    units = UnitOfMeasurement.query.filter_by(is_active=True).all()
    suppliers = Supplier.query.filter_by(is_active=True).all()
    
    return render_template(
        'inventory/edit.html',
        item=item,
        categories=categories,
        locations=locations,
        units=units,
        suppliers=suppliers,
        inventory_categories=INVENTORY_CATEGORIES,
        storage_locations=STORAGE_LOCATIONS
    )


@inventory_bp.route('/<int:item_id>/delete', methods=['POST'])
@login_required
def delete(item_id):
    """Delete (deactivate) inventory item"""
    if not current_user.can_delete():
        flash('Access denied. Admin permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    item = InventoryItem.query.get_or_404(item_id)
    item.is_active = False
    db.session.commit()
    
    flash(f'Item "{item.name}" has been deleted.', 'success')
    return redirect(url_for('inventory.index'))


@inventory_bp.route('/<int:item_id>/adjust-stock', methods=['GET', 'POST'])
@login_required
def adjust_stock(item_id):
    """Adjust stock quantity"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    item = InventoryItem.query.get_or_404(item_id)
    
    if request.method == 'POST':
        adjustment_type = request.form.get('adjustment_type')
        quantity = float(request.form.get('quantity', 0))
        reason = request.form.get('reason')
        reason_notes = request.form.get('reason_notes')
        
        if quantity <= 0:
            flash('Quantity must be greater than 0.', 'danger')
            return redirect(url_for('inventory.adjust_stock', item_id=item_id))
        
        # Calculate new quantity
        if adjustment_type == 'addition':
            new_quantity = item.current_quantity + quantity
        else:
            new_quantity = item.current_quantity - quantity
            if new_quantity < 0:
                flash('Cannot reduce below 0.', 'danger')
                return redirect(url_for('inventory.adjust_stock', item_id=item_id))
        
        # Check if approval is required for large adjustments
        requires_approval = quantity > (item.current_quantity * 0.2)  # More than 20%
        
        # Create adjustment record
        adjustment = StockAdjustment(
            item_id=item_id,
            adjustment_type=adjustment_type,
            quantity=quantity,
            reason=reason,
            reason_notes=reason_notes,
            quantity_before=item.current_quantity,
            quantity_after=new_quantity,
            requires_approval=requires_approval,
            created_by=current_user.id
        )
        
        # If doesn't require approval, apply immediately
        if not requires_approval:
            item.current_quantity = new_quantity
            item.updated_at = datetime.utcnow()
        
        # Create transaction record
        transaction = Transaction(
            item_id=item_id,
            transaction_type=TransactionType.ADJUSTMENT.value,
            quantity=quantity if adjustment_type == 'addition' else -quantity,
            unit_price=item.unit_price,
            total_amount=quantity * float(item.unit_price or 0),
            notes=f"{adjustment_type}: {reason}",
            performed_by=current_user.id
        )
        
        db.session.add(adjustment)
        db.session.add(transaction)
        
        if not requires_approval:
            db.session.commit()
            flash(f'Stock adjusted successfully! New quantity: {new_quantity}', 'success')
        else:
            db.session.commit()
            flash('Stock adjustment submitted for approval.', 'info')
        
        return redirect(url_for('inventory.view', item_id=item_id))
    
    from config import ADJUSTMENT_REASONS
    
    return render_template(
        'inventory/adjust_stock.html',
        item=item,
        adjustment_reasons=ADJUSTMENT_REASONS
    )


@inventory_bp.route('/categories')
@login_required
def categories():
    """Manage categories"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('inventory/categories.html', categories=categories)


@inventory_bp.route('/locations')
@login_required
def locations():
    """Manage storage locations"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('inventory.index'))
    
    locations = StorageLocation.query.filter_by(is_active=True).all()
    return render_template('inventory/locations.html', locations=locations)


@inventory_bp.route('/export')
@login_required
def export_inventory():
    """Export inventory to CSV/Excel"""
    from flask import send_file
    import io
    import csv
    
    # Get all active items
    items = InventoryItem.query.filter_by(is_active=True).all()
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Code', 'Name', 'Category', 'Quantity', 'Unit', 
        'Unit Price', 'Total Value', 'Reorder Level', 
        'Storage Location', 'Expiry Date', 'Status'
    ])
    
    # Data
    for item in items:
        writer.writerow([
            item.code,
            item.name,
            item.category.name if item.category else '',
            item.current_quantity,
            item.unit.abbreviation if item.unit else '',
            float(item.unit_price or 0),
            item.total_value,
            item.reorder_level,
            item.storage_location.name if item.storage_location else '',
            item.expiry_date.strftime('%Y-%m-%d') if item.expiry_date else '',
            'Low Stock' if item.is_low_stock else ('Out of Stock' if item.current_quantity <= 0 else 'OK')
        ])
    
    # Return as file
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'inventory_export_{datetime.utcnow().strftime("%Y%m%d")}.csv'
    )
