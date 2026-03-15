"""
Restaurant Inventory Management System - Database Models
For Ghanaian Restaurants
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from enum import Enum

db = SQLAlchemy()


class UserRole(Enum):
    """User roles for role-based access control"""
    ADMIN = 'admin'
    MANAGER = 'manager'
    STAFF = 'staff'


class User(UserMixin, db.Model):
    """User model for authentication and authorization"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), nullable=False, default=UserRole.STAFF.value)
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    branch = db.relationship('Branch', back_populates='users')
    audit_logs = db.relationship('AuditLog', back_populates='user', lazy='dynamic')
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def has_role(self, role):
        """Check if user has specific role"""
        if self.role == UserRole.ADMIN.value:
            return True
        return self.role == role
    
    def can_edit(self):
        """Check if user can edit (Admin or Manager)"""
        return self.role in [UserRole.ADMIN.value, UserRole.MANAGER.value]
    
    def can_delete(self):
        """Check if user can delete (Admin only)"""
        return self.role == UserRole.ADMIN.value
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Branch(db.Model):
    """Branch/Outlet model for multi-branch support"""
    __tablename__ = 'branches'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    address = db.Column(db.Text)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    users = db.relationship('User', back_populates='branch')
    inventory_items = db.relationship('InventoryItem', back_populates='branch', lazy='dynamic')
    transactions = db.relationship('Transaction', back_populates='branch', lazy='dynamic')
    purchase_orders = db.relationship('PurchaseOrder', back_populates='branch', lazy='dynamic')
    
    def __repr__(self):
        return f'<Branch {self.name}>'


class Category(db.Model):
    """Inventory category model"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(200))
    color = db.Column(db.String(7))  # Hex color code
    icon = db.Column(db.String(50))  # Icon class name
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    inventory_items = db.relationship('InventoryItem', back_populates='category')
    
    def __repr__(self):
        return f'<Category {self.name}>'


class StorageLocation(db.Model):
    """Storage location model"""
    __tablename__ = 'storage_locations'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(200))
    temperature = db.Column(db.String(20))  # Room temp, Chiller, Freezer, etc.
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    inventory_items = db.relationship('InventoryItem', back_populates='storage_location')
    
    def __repr__(self):
        return f'<StorageLocation {self.name}>'


class UnitOfMeasurement(db.Model):
    """Unit of measurement model"""
    __tablename__ = 'units_of_measurement'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), nullable=False)
    abbreviation = db.Column(db.String(10), nullable=False)
    unit_type = db.Column(db.String(20))  # weight, volume, count
    is_ghana_specific = db.Column(db.Boolean, default=False)
    conversion_factor = db.Column(db.Float)  # Factor to convert to base unit
    base_unit_id = db.Column(db.Integer, db.ForeignKey('units_of_measurement.id'))
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    base_unit = db.relationship('UnitOfMeasurement', remote_side=[id])
    inventory_items = db.relationship('InventoryItem', back_populates='unit')
    recipe_ingredients = db.relationship('RecipeIngredient', back_populates='unit')
    
    def __repr__(self):
        return f'<Unit {self.abbreviation}>'


class Supplier(db.Model):
    """Supplier model"""
    __tablename__ = 'suppliers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True)
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    city = db.Column(db.String(50))
    region = db.Column(db.String(50))  # Greater Accra, Ashanti, etc.
    payment_terms = db.Column(db.String(50))  # Net 30, Net 60, etc.
    rating = db.Column(db.Integer, default=3)  # 1-5 stars
    tax_id = db.Column(db.String(50))  # TIN number
    bank_account = db.Column(db.String(50))
    bank_name = db.Column(db.String(100))
    momo_number = db.Column(db.String(20))  # Mobile money number
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    purchase_orders = db.relationship('PurchaseOrder', back_populates='supplier', lazy='dynamic')
    supplier_items = db.relationship('SupplierItem', back_populates='supplier', lazy='dynamic')
    
    def __repr__(self):
        return f'<Supplier {self.name}>'


class InventoryItem(db.Model):
    """Main inventory item model"""
    __tablename__ = 'inventory_items'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(30), unique=True)  # SKU or barcode
    barcode = db.Column(db.String(50), unique=True)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    unit_id = db.Column(db.Integer, db.ForeignKey('units_of_measurement.id'))
    storage_location_id = db.Column(db.Integer, db.ForeignKey('storage_locations.id'))
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    
    # Stock levels
    current_quantity = db.Column(db.Float, default=0)
    reorder_level = db.Column(db.Float, default=0)
    maximum_level = db.Column(db.Float, default=0)
    
    # Pricing
    unit_price = db.Column(db.Numeric(12, 2), default=0)  # Purchase price
    selling_price = db.Column(db.Numeric(12, 2), default=0)  # For reference
    
    # Tracking
    expiry_date = db.Column(db.Date)
    batch_number = db.Column(db.String(50))
    lot_number = db.Column(db.String(50))
    
    # Preferred supplier
    preferred_supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    
    # Status
    is_tracked = db.Column(db.Boolean, default=True)  # Track quantity?
    is_perishable = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_restocked = db.Column(db.DateTime)
    
    # Relationships
    category = db.relationship('Category', back_populates='inventory_items')
    unit = db.relationship('UnitOfMeasurement', back_populates='inventory_items')
    storage_location = db.relationship('StorageLocation', back_populates='inventory_items')
    branch = db.relationship('Branch', back_populates='inventory_items')
    preferred_supplier = db.relationship('Supplier', foreign_keys=[preferred_supplier_id])
    transactions = db.relationship('Transaction', back_populates='item', lazy='dynamic')
    recipe_ingredients = db.relationship('RecipeIngredient', back_populates='item', lazy='dynamic')
    supplier_items = db.relationship('SupplierItem', back_populates='item', lazy='dynamic')
    stock_adjustments = db.relationship('StockAdjustment', back_populates='item', lazy='dynamic')
    
    def __repr__(self):
        return f'<InventoryItem {self.name}>'
    
    @property
    def total_value(self):
        """Calculate total value of current stock"""
        return float(self.current_quantity) * float(self.unit_price or 0)
    
    @property
    def is_low_stock(self):
        """Check if item is below reorder level"""
        return self.current_quantity <= self.reorder_level
    
    @property
    def is_near_expiry(self):
        """Check if item is near expiry (within 7 days)"""
        if not self.expiry_date or not self.is_perishable:
            return False
        from datetime import timedelta
        return self.expiry_date <= datetime.utcnow().date() + timedelta(days=7)
    
    @property
    def is_expired(self):
        """Check if item has expired"""
        if not self.expiry_date or not self.is_perishable:
            return False
        return self.expiry_date < datetime.utcnow().date()


class SupplierItem(db.Model):
    """Many-to-many relationship between suppliers and items"""
    __tablename__ = 'supplier_items'
    
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    supplier_sku = db.Column(db.String(50))  # Supplier's item code
    unit_price = db.Column(db.Numeric(12, 2))
    minimum_order_quantity = db.Column(db.Float, default=1)
    lead_time_days = db.Column(db.Integer, default=7)
    is_preferred = db.Column(db.Boolean, default=False)
    last_order_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    supplier = db.relationship('Supplier', back_populates='supplier_items')
    item = db.relationship('InventoryItem', back_populates='supplier_items')
    
    def __repr__(self):
        return f'<SupplierItem {self.supplier.name} - {self.item.name}>'


class TransactionType(Enum):
    """Types of inventory transactions"""
    PURCHASE = 'purchase'
    USAGE = 'usage'
    ADJUSTMENT = 'adjustment'
    WASTE = 'waste'
    RETURN = 'return'
    TRANSFER_IN = 'transfer_in'
    TRANSFER_OUT = 'transfer_out'
    START = 'start'  # Initial stock


class Transaction(db.Model):
    """Inventory transaction model for tracking stock movements"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    transaction_type = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Float, nullable=False)  # Positive for additions, negative for deductions
    unit_price = db.Column(db.Numeric(12, 2))  # Price at time of transaction
    total_amount = db.Column(db.Numeric(12, 2))  # Total value
    batch_number = db.Column(db.String(50))
    lot_number = db.Column(db.String(50))
    expiry_date = db.Column(db.Date)
    reference_number = db.Column(db.String(50))  # PO number, recipe ID, etc.
    notes = db.Column(db.Text)
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    item = db.relationship('InventoryItem', back_populates='transactions')
    branch = db.relationship('Branch', back_populates='transactions')
    user = db.relationship('User')
    
    def __repr__(self):
        return f'<Transaction {self.transaction_type} - {self.item.name}>'


class PurchaseOrderStatus(Enum):
    """Purchase order status"""
    DRAFT = 'draft'
    SENT = 'sent'
    CONFIRMED = 'confirmed'
    PARTIALLY_RECEIVED = 'partially_received'
    RECEIVED = 'received'
    CANCELLED = 'cancelled'


class PurchaseOrder(db.Model):
    """Purchase order model"""
    __tablename__ = 'purchase_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    status = db.Column(db.String(20), default=PurchaseOrderStatus.DRAFT.value)
    
    # Dates
    order_date = db.Column(db.Date, default=datetime.utcnow)
    expected_delivery = db.Column(db.Date)
    received_date = db.Column(db.Date)
    
    # Financial
    subtotal = db.Column(db.Numeric(12, 2), default=0)
    tax_amount = db.Column(db.Numeric(12, 2), default=0)
    discount_amount = db.Column(db.Numeric(12, 2), default=0)
    total_amount = db.Column(db.Numeric(12, 2), default=0)
    
    # Payment
    payment_terms = db.Column(db.String(50))
    payment_status = db.Column(db.String(20), default='pending')  # pending, partial, paid
    paid_amount = db.Column(db.Numeric(12, 2), default=0)
    
    # Notes
    notes = db.Column(db.Text)
    delivery_notes = db.Column(db.Text)
    
    # User
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    supplier = db.relationship('Supplier', back_populates='purchase_orders')
    branch = db.relationship('Branch', back_populates='purchase_orders')
    items = db.relationship('PurchaseOrderItem', back_populates='order', lazy='dynamic', cascade='all, delete-orphan')
    user_created = db.relationship('User', foreign_keys=[created_by])
    user_approved = db.relationship('User', foreign_keys=[approved_by])
    
    def __repr__(self):
        return f'<PurchaseOrder {self.po_number}>'
    
    @property
    def total_received(self):
        """Calculate total received amount"""
        return sum(item.received_quantity * float(item.unit_price or 0) for item in self.items)
    
    @property
    def is_fully_received(self):
        """Check if order is fully received"""
        return all(item.received_quantity >= item.quantity for item in self.items)


class PurchaseOrderItem(db.Model):
    """Purchase order item model"""
    __tablename__ = 'purchase_order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    
    # Quantities
    quantity = db.Column(db.Float, nullable=False)
    received_quantity = db.Column(db.Float, default=0)
    rejected_quantity = db.Column(db.Float, default=0)
    
    # Pricing
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    total_price = db.Column(db.Numeric(12, 2), nullable=False)
    
    # Tracking
    batch_number = db.Column(db.String(50))
    lot_number = db.Column(db.String(50))
    expiry_date = db.Column(db.Date)
    
    # Relationships
    order = db.relationship('PurchaseOrder', back_populates='items')
    item = db.relationship('InventoryItem')
    
    def __repr__(self):
        return f'<POItem {self.item.name}>'


class StockAdjustment(db.Model):
    """Stock adjustment model for manual adjustments"""
    __tablename__ = 'stock_adjustments'
    
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    
    # Adjustment details
    adjustment_type = db.Column(db.String(20), nullable=False)  # addition, deduction
    quantity = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(50), nullable=False)
    reason_notes = db.Column(db.Text)
    
    # Before and after
    quantity_before = db.Column(db.Float, nullable=False)
    quantity_after = db.Column(db.Float, nullable=False)
    
    # Approval workflow
    requires_approval = db.Column(db.Boolean, default=False)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approval_date = db.Column(db.DateTime)
    approval_notes = db.Column(db.Text)
    
    # User
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    item = db.relationship('InventoryItem', back_populates='stock_adjustments')
    branch = db.relationship('Branch')
    user_created = db.relationship('User', foreign_keys=[created_by])
    user_approved = db.relationship('User', foreign_keys=[approved_by])
    
    def __repr__(self):
        return f'<StockAdjustment {self.item.name} - {self.adjustment_type}>'


class Recipe(db.Model):
    """Recipe model for menu items"""
    __tablename__ = 'recipes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True)  # Recipe code
    description = db.Column(db.Text)
    category = db.Column(db.String(50))  # Appetizer, Main, Side, Dessert, Beverage
    yield_quantity = db.Column(db.Float, default=1)  # Number of portions
    yield_unit = db.Column(db.String(20), default='portion')
    
    # Pricing
    selling_price = db.Column(db.Numeric(12, 2), default=0)
    target_food_cost_percent = db.Column(db.Numeric(5, 2), default=30)  # Target food cost %
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_available = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    ingredients = db.relationship('RecipeIngredient', back_populates='recipe', lazy='dynamic', cascade='all, delete-orphan')
    usage_records = db.relationship('RecipeUsage', back_populates='recipe', lazy='dynamic')
    
    def __repr__(self):
        return f'<Recipe {self.name}>'
    
    @property
    def total_cost(self):
        """Calculate total ingredient cost"""
        return sum(ingredient.total_cost for ingredient in self.ingredients)
    
    @property
    def cost_per_portion(self):
        """Calculate cost per portion"""
        return self.total_cost / self.yield_quantity if self.yield_quantity > 0 else 0
    
    @property
    def food_cost_percent(self):
        """Calculate actual food cost percentage"""
        if self.selling_price and float(self.selling_price) > 0:
            return (self.cost_per_portion / float(self.selling_price)) * 100
        return 0
    
    @property
    def suggested_price(self):
        """Suggest selling price based on target food cost"""
        if self.target_food_cost_percent and float(self.target_food_cost_percent) > 0:
            return self.total_cost / (float(self.target_food_cost_percent) / 100) / self.yield_quantity
        return 0


class RecipeIngredient(db.Model):
    """Recipe ingredient model"""
    __tablename__ = 'recipe_ingredients'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    unit_id = db.Column(db.Integer, db.ForeignKey('units_of_measurement.id'))
    
    # Quantities
    quantity = db.Column(db.Float, nullable=False)
    quantity_in_stock_unit = db.Column(db.Float)  # Converted to stock unit
    
    # Notes
    notes = db.Column(db.String(200))
    is_optional = db.Column(db.Boolean, default=False)
    
    # Relationships
    recipe = db.relationship('Recipe', back_populates='ingredients')
    item = db.relationship('InventoryItem', back_populates='recipe_ingredients')
    unit = db.relationship('UnitOfMeasurement', back_populates='recipe_ingredients')
    
    def __repr__(self):
        return f'<RecipeIngredient {self.item.name}>'
    
    @property
    def total_cost(self):
        """Calculate total cost for this ingredient"""
        return float(self.quantity_in_stock_unit or self.quantity) * float(self.item.unit_price or 0)


class RecipeUsage(db.Model):
    """Recipe usage tracking model"""
    __tablename__ = 'recipe_usage'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    
    # Usage details
    portions_served = db.Column(db.Float, nullable=False)
    quantity_used = db.Column(db.Float, nullable=False)  # Actual quantity used
    quantity_theoretical = db.Column(db.Float)  # Expected quantity based on recipe
    
    # Date/time
    usage_date = db.Column(db.Date, default=datetime.utcnow)
    shift = db.Column(db.String(20))  # Breakfast, Lunch, Dinner
    
    # Notes
    notes = db.Column(db.Text)
    
    # User
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    recipe = db.relationship('Recipe', back_populates='usage_records')
    branch = db.relationship('Branch')
    user = db.relationship('User')
    
    def __repr__(self):
        return f'<RecipeUsage {self.recipe.name}>'
    
    @property
    def variance(self):
        """Calculate variance between theoretical and actual"""
        if self.quantity_theoretical:
            return self.quantity_used - self.quantity_theoretical
        return 0
    
    @property
    def variance_percent(self):
        """Calculate variance percentage"""
        if self.quantity_theoretical and self.quantity_theoretical > 0:
            return (self.variance / self.quantity_theoretical) * 100
        return 0


class AlertType(Enum):
    """Types of alerts"""
    LOW_STOCK = 'low_stock'
    EXPIRY_WARNING = 'expiry_warning'
    EXPIRED = 'expired'
    OUT_OF_STOCK = 'out_of_stock'
    REORDER_SUGGESTION = 'reorder_suggestion'


class Alert(db.Model):
    """Alert model for notifications"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(30), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'))
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'))
    
    # Alert details
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text)
    severity = db.Column(db.String(20), default='info')  # info, warning, critical
    
    # Status
    is_read = db.Column(db.Boolean, default=False)
    is_dismissed = db.Column(db.Boolean, default=False)
    
    # Notification
    email_sent = db.Column(db.Boolean, default=False)
    sms_sent = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    read_at = db.Column(db.DateTime)
    
    # Relationships
    item = db.relationship('InventoryItem')
    branch = db.relationship('Branch')
    
    def __repr__(self):
        return f'<Alert {self.alert_type}>'


class AuditLog(db.Model):
    """Audit log for tracking user actions"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(50), nullable=False)
    entity_type = db.Column(db.String(50))  # User, InventoryItem, etc.
    entity_id = db.Column(db.Integer)
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = db.relationship('User', back_populates='audit_logs')
    
    def __repr__(self):
        return f'<AuditLog {self.action}>'
