"""
Purchase orders routes
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import or_, and_
from datetime import datetime, timedelta
from app.models import db, PurchaseOrder, PurchaseOrderItem, InventoryItem, Supplier, Transaction, TransactionType
from config import calculate_ghana_tax

purchase_orders_bp = Blueprint('purchase_orders', __name__)


def generate_po_number():
    """Generate PO number"""
    last_po = PurchaseOrder.query.order_by(PurchaseOrder.id.desc()).first()
    next_id = (last_po.id + 1) if last_po else 1
    date_str = datetime.utcnow().strftime('%Y%m%d')
    return f"PO-{date_str}-{next_id:04d}"


@purchase_orders_bp.route('/')
@login_required
def index():
    """Purchase orders list"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    supplier_id = request.args.get('supplier_id', type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    query = PurchaseOrder.query
    
    if search:
        query = query.filter(
            or_(
                PurchaseOrder.po_number.ilike(f'%{search}%'),
                PurchaseOrder.notes.ilike(f'%{search}%')
            )
        )
    
    if status:
        query = query.filter(PurchaseOrder.status == status)
    
    if supplier_id:
        query = query.filter(PurchaseOrder.supplier_id == supplier_id)
    
    if date_from:
        date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
        query = query.filter(PurchaseOrder.order_date >= date_from_obj)
    
    if date_to:
        date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
        query = query.filter(PurchaseOrder.order_date <= date_to_obj)
    
    query = query.order_by(PurchaseOrder.created_at.desc())
    orders = query.paginate(page=page, per_page=per_page, error_out=False)
    
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    
    return render_template(
        'purchase_orders/index.html',
        orders=orders,
        suppliers=suppliers,
        search=search,
        selected_status=status,
        selected_supplier=supplier_id,
        date_from=date_from,
        date_to=date_to
    )


@purchase_orders_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create new purchase order"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('purchase_orders.index'))
    
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id', type=int)
        expected_delivery = request.form.get('expected_delivery')
        notes = request.form.get('notes')
        
        if expected_delivery:
            expected_delivery = datetime.strptime(expected_delivery, '%Y-%m-%d').date()
        
        # Generate PO number
        po_number = generate_po_number()
        
        po = PurchaseOrder(
            po_number=po_number,
            supplier_id=supplier_id,
            status='draft',
            expected_delivery=expected_delivery,
            notes=notes,
            payment_terms=request.form.get('payment_terms'),
            created_by=current_user.id
        )
        
        db.session.add(po)
        db.session.commit()
        
        flash(f'Purchase order {po_number} created!', 'success')
        return redirect(url_for('purchase_orders.edit', po_id=po.id))
    
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    return render_template('purchase_orders/create.html', suppliers=suppliers)


@purchase_orders_bp.route('/<int:po_id>')
@login_required
def view(po_id):
    """View purchase order"""
    po = PurchaseOrder.query.get_or_404(po_id)
    
    # Calculate totals
    subtotal = sum(item.quantity * float(item.unit_price) for item in po.items)
    tax_amount = subtotal * 0.15  # 15% VAT
    total = subtotal + tax_amount
    
    # Calculate received
    total_received = sum(item.received_quantity for item in po.items)
    total_ordered = sum(item.quantity for item in po.items)
    
    return render_template(
        'purchase_orders/view.html',
        po=po,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total=total,
        total_received=total_received,
        total_ordered=total_ordered
    )


@purchase_orders_bp.route('/<int:po_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(po_id):
    """Edit purchase order"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('purchase_orders.index'))
    
    po = PurchaseOrder.query.get_or_404(po_id)
    
    if po.status not in ['draft', 'sent']:
        flash('Cannot edit this purchase order.', 'danger')
        return redirect(url_for('purchase_orders.view', po_id=po_id))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_header':
            po.supplier_id = request.form.get('supplier_id', type=int)
            po.expected_delivery = datetime.strptime(request.form.get('expected_delivery'), '%Y-%m-%d').date() if request.form.get('expected_delivery') else None
            po.notes = request.form.get('notes')
            po.payment_terms = request.form.get('payment_terms')
            db.session.commit()
            flash('Purchase order updated!', 'success')
        
        elif action == 'add_item':
            item_id = request.form.get('item_id', type=int)
            quantity = float(request.form.get('quantity'))
            unit_price = float(request.form.get('unit_price'))
            
            # Check if item already in PO
            existing = next((i for i in po.items if i.item_id == item_id), None)
            if existing:
                existing.quantity += quantity
                existing.unit_price = unit_price
                existing.total_price = existing.quantity * unit_price
            else:
                po_item = PurchaseOrderItem(
                    order_id=po.id,
                    item_id=item_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    total_price=quantity * unit_price
                )
                db.session.add(po_item)
            
            db.session.commit()
            flash('Item added!', 'success')
        
        elif action == 'update_item':
            item_id = request.form.get('item_id', type=int)
            po_item = PurchaseOrderItem.query.filter_by(id=item_id).first()
            if po_item:
                po_item.quantity = float(request.form.get('quantity'))
                po_item.unit_price = float(request.form.get('unit_price'))
                po_item.total_price = po_item.quantity * po_item.unit_price
                db.session.commit()
                flash('Item updated!', 'success')
        
        elif action == 'remove_item':
            item_id = request.form.get('item_id', type=int)
            po_item = PurchaseOrderItem.query.filter_by(id=item_id).first()
            if po_item:
                db.session.delete(po_item)
                db.session.commit()
                flash('Item removed!', 'success')
        
        elif action == 'send':
            po.status = 'sent'
            db.session.commit()
            flash('Purchase order sent to supplier!', 'success')
        
        return redirect(url_for('purchase_orders.edit', po_id=po_id))
    
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    
    # Get supplier's items
    supplier_items = []
    if po.supplier:
        supplier_items = SupplierItem.query.filter_by(supplier_id=po.supplier_id).all()
    
    # Get available inventory items
    available_items = InventoryItem.query.filter_by(is_active=True).order_by(InventoryItem.name).all()
    
    return render_template(
        'purchase_orders/edit.html',
        po=po,
        suppliers=suppliers,
        supplier_items=supplier_items,
        available_items=available_items
    )


@purchase_orders_bp.route('/<int:po_id>/receive', methods=['GET', 'POST'])
@login_required
def receive(po_id):
    """Receive items against purchase order"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('purchase_orders.index'))
    
    po = PurchaseOrder.query.get_or_404(po_id)
    
    if po.status not in ['sent', 'confirmed', 'partially_received']:
        flash('This purchase order cannot receive items.', 'danger')
        return redirect(url_for('purchase_orders.view', po_id=po_id))
    
    if request.method == 'POST':
        # Process receiving
        for item in po.items:
            received_qty_key = f'received_{item.id}'
            if received_qty_key in request.form:
                received_qty = float(request.form.get(received_qty_key, 0))
                rejected_qty = float(request.form.get(f'rejected_{item.id}', 0))
                
                if received_qty > 0:
                    # Update received quantity
                    item.received_quantity += received_qty
                    item.rejected_quantity += rejected_qty
                    
                    # Create inventory transaction
                    transaction = Transaction(
                        item_id=item.item_id,
                        transaction_type=TransactionType.PURCHASE.value,
                        quantity=received_qty,
                        unit_price=item.unit_price,
                        total_amount=received_qty * item.unit_price,
                        batch_number=item.batch_number,
                        lot_number=item.lot_number,
                        expiry_date=item.expiry_date,
                        reference_number=po.po_number,
                        performed_by=current_user.id
                    )
                    db.session.add(transaction)
                    
                    # Update inventory item quantity
                    item_obj = InventoryItem.query.get(item.item_id)
                    item_obj.current_quantity += received_qty
                    item_obj.last_restocked = datetime.utcnow()
                    
                    if item.batch_number:
                        item_obj.batch_number = item.batch_number
                    if item.lot_number:
                        item_obj.lot_number = item.lot_number
                    if item.expiry_date:
                        item_obj.expiry_date = item.expiry_date
        
        # Update PO status
        if po.is_fully_received:
            po.status = 'received'
            po.received_date = datetime.utcnow()
        else:
            po.status = 'partially_received'
        
        db.session.commit()
        flash('Items received successfully!', 'success')
        return redirect(url_for('purchase_orders.view', po_id=po_id))
    
    return render_template('purchase_orders/receive.html', po=po)


@purchase_orders_bp.route('/<int:po_id>/cancel', methods=['POST'])
@login_required
def cancel(po_id):
    """Cancel purchase order"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('purchase_orders.index'))
    
    po = PurchaseOrder.query.get_or_404(po_id)
    
    if po.status == 'received':
        flash('Cannot cancel a received purchase order.', 'danger')
        return redirect(url_for('purchase_orders.view', po_id=po_id))
    
    po.status = 'cancelled'
    db.session.commit()
    
    flash('Purchase order cancelled.', 'success')
    return redirect(url_for('purchase_orders.index'))


@purchase_orders_bp.route('/<int:po_id>/approve', methods=['POST'])
@login_required
def approve(po_id):
    """Approve purchase order"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('purchase_orders.index'))
    
    po = PurchaseOrder.query.get_or_404(po_id)
    
    po.status = 'confirmed'
    po.approved_by = current_user.id
    db.session.commit()
    
    flash('Purchase order approved!', 'success')
    return redirect(url_for('purchase_orders.view', po_id=po_id))
