"""
Supplier management routes
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import or_
from datetime import datetime
from app.models import db, Supplier, PurchaseOrder, InventoryItem, SupplierItem

suppliers_bp = Blueprint('suppliers', __name__)


@suppliers_bp.route('/')
@login_required
def index():
    """Suppliers list page"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    search = request.args.get('search', '')
    rating = request.args.get('rating', '')
    
    query = Supplier.query.filter(Supplier.is_active == True)
    
    if search:
        query = query.filter(
            or_(
                Supplier.name.ilike(f'%{search}%'),
                Supplier.code.ilike(f'%{search}%'),
                Supplier.contact_person.ilike(f'%{search}%'),
                Supplier.phone.ilike(f'%{search}%'),
                Supplier.email.ilike(f'%{search}%')
            )
        )
    
    if rating:
        query = query.filter(Supplier.rating >= int(rating))
    
    query = query.order_by(Supplier.name)
    suppliers = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template(
        'suppliers/index.html',
        suppliers=suppliers,
        search=search,
        selected_rating=rating
    )


@suppliers_bp.route('/<int:supplier_id>')
@login_required
def view(supplier_id):
    """View supplier details"""
    supplier = Supplier.query.get_or_404(supplier_id)
    
    # Get purchase orders
    purchase_orders = PurchaseOrder.query.filter_by(
        supplier_id=supplier_id
    ).order_by(PurchaseOrder.created_at.desc()).limit(10).all()
    
    # Get supplier items
    supplier_items = SupplierItem.query.filter_by(
        supplier_id=supplier_id
    ).all()
    
    # Calculate total ordered
    total_ordered = db.session.query(
        db.func.sum(PurchaseOrder.total_amount)
    ).filter(PurchaseOrder.supplier_id == supplier_id).scalar() or 0
    
    return render_template(
        'suppliers/view.html',
        supplier=supplier,
        purchase_orders=purchase_orders,
        supplier_items=supplier_items,
        total_ordered=total_ordered
    )


@suppliers_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create new supplier"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('suppliers.index'))
    
    if request.method == 'POST':
        # Generate supplier code
        last_supplier = Supplier.query.order_by(Supplier.id.desc()).first()
        next_id = (last_supplier.id + 1) if last_supplier else 1
        code = f"SUP{next_id:03d}"
        
        supplier = Supplier(
            name=request.form.get('name'),
            code=code,
            contact_person=request.form.get('contact_person'),
            email=request.form.get('email'),
            phone=request.form.get('phone'),
            address=request.form.get('address'),
            city=request.form.get('city'),
            region=request.form.get('region'),
            payment_terms=request.form.get('payment_terms'),
            rating=int(request.form.get('rating', 3)),
            tax_id=request.form.get('tax_id'),
            bank_account=request.form.get('bank_account'),
            bank_name=request.form.get('bank_name'),
            momo_number=request.form.get('momo_number'),
            notes=request.form.get('notes'),
            is_active=True
        )
        
        db.session.add(supplier)
        db.session.commit()
        
        flash(f'Supplier "{supplier.name}" created successfully!', 'success')
        return redirect(url_for('suppliers.view', supplier_id=supplier.id))
    
    return render_template('suppliers/create.html')


@suppliers_bp.route('/<int:supplier_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(supplier_id):
    """Edit supplier"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('suppliers.index'))
    
    supplier = Supplier.query.get_or_404(supplier_id)
    
    if request.method == 'POST':
        supplier.name = request.form.get('name')
        supplier.contact_person = request.form.get('contact_person')
        supplier.email = request.form.get('email')
        supplier.phone = request.form.get('phone')
        supplier.address = request.form.get('address')
        supplier.city = request.form.get('city')
        supplier.region = request.form.get('region')
        supplier.payment_terms = request.form.get('payment_terms')
        supplier.rating = int(request.form.get('rating', 3))
        supplier.tax_id = request.form.get('tax_id')
        supplier.bank_account = request.form.get('bank_account')
        supplier.bank_name = request.form.get('bank_name')
        supplier.momo_number = request.form.get('momo_number')
        supplier.notes = request.form.get('notes')
        
        db.session.commit()
        
        flash(f'Supplier "{supplier.name}" updated successfully!', 'success')
        return redirect(url_for('suppliers.view', supplier_id=supplier_id))
    
    return render_template('suppliers/edit.html', supplier=supplier)


@suppliers_bp.route('/<int:supplier_id>/delete', methods=['POST'])
@login_required
def delete(supplier_id):
    """Delete (deactivate) supplier"""
    if not current_user.can_delete():
        flash('Access denied. Admin permission required.', 'danger')
        return redirect(url_for('suppliers.index'))
    
    supplier = Supplier.query.get_or_404(supplier_id)
    supplier.is_active = False
    db.session.commit()
    
    flash(f'Supplier "{supplier.name}" has been deleted.', 'success')
    return redirect(url_for('suppliers.index'))


@suppliers_bp.route('/<int:supplier_id>/items', methods=['GET', 'POST'])
@login_required
def manage_items(supplier_id):
    """Manage supplier's items"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('suppliers.index'))
    
    supplier = Supplier.query.get_or_404(supplier_id)
    
    if request.method == 'POST':
        # Add item to supplier
        item_id = request.form.get('item_id', type=int)
        supplier_sku = request.form.get('supplier_sku')
        unit_price = float(request.form.get('unit_price', 0))
        minimum_order_quantity = float(request.form.get('minimum_order_quantity', 1))
        lead_time_days = int(request.form.get('lead_time_days', 7))
        
        # Check if already exists
        existing = SupplierItem.query.filter_by(
            supplier_id=supplier_id,
            item_id=item_id
        ).first()
        
        if existing:
            existing.supplier_sku = supplier_sku
            existing.unit_price = unit_price
            existing.minimum_order_quantity = minimum_order_quantity
            existing.lead_time_days = lead_time_days
        else:
            supplier_item = SupplierItem(
                supplier_id=supplier_id,
                item_id=item_id,
                supplier_sku=supplier_sku,
                unit_price=unit_price,
                minimum_order_quantity=minimum_order_quantity,
                lead_time_days=lead_time_days
            )
            db.session.add(supplier_item)
        
        db.session.commit()
        flash('Item added to supplier successfully!', 'success')
        return redirect(url_for('suppliers.manage_items', supplier_id=supplier_id))
    
    # Get current supplier items
    supplier_items = SupplierItem.query.filter_by(supplier_id=supplier_id).all()
    supplier_item_ids = [si.item_id for si in supplier_items]
    
    # Get available items
    available_items = InventoryItem.query.filter(
        InventoryItem.is_active == True,
        ~InventoryItem.id.in_(supplier_item_ids) if supplier_item_ids else True
    ).order_by(InventoryItem.name).all()
    
    return render_template(
        'suppliers/manage_items.html',
        supplier=supplier,
        supplier_items=supplier_items,
        available_items=available_items
    )


@suppliers_bp.route('/<int:supplier_id>/set-preferred/<int:item_id>', methods=['POST'])
@login_required
def set_preferred_item(supplier_id, item_id):
    """Set item as preferred supplier"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('suppliers.index'))
    
    # Remove preferred from other suppliers for this item
    SupplierItem.query.filter(
        SupplierItem.item_id == item_id
    ).update({'is_preferred': False})
    
    # Set this supplier as preferred
    supplier_item = SupplierItem.query.filter_by(
        supplier_id=supplier_id,
        item_id=item_id
    ).first()
    
    if supplier_item:
        supplier_item.is_preferred = True
        
        # Update inventory item's preferred supplier
        item = InventoryItem.query.get(item_id)
        item.preferred_supplier_id = supplier_id
        
        db.session.commit()
        flash('Preferred supplier updated!', 'success')
    else:
        flash('Supplier item not found.', 'danger')
    
    return redirect(url_for('suppliers.view', supplier_id=supplier_id))
