"""
Seed data for the application
Contains Ghanaian ingredients, suppliers, and recipes
"""

from app.models import db, Category, StorageLocation, UnitOfMeasurement, Branch, User, Supplier, InventoryItem
from datetime import datetime, timedelta
import random


def initialize_default_data():
    """Initialize default data for the application"""
    
    # Check if data already exists
    if Category.query.first() is not None:
        return
    
    # Create categories
    categories_data = [
        ('Produce', 'Fresh vegetables and fruits', '#28a745'),
        ('Meat & Poultry', 'Fresh meat and chicken', '#dc3545'),
        ('Seafood', 'Fresh and frozen fish', '#17a2b8'),
        ('Dairy', 'Milk, cheese, and dairy products', '#ffc107'),
        ('Dry Goods', 'Rice, flour, beans, etc.', '#6c757d'),
        ('Beverages', 'Drinks and beverages', '#007bff'),
        ('Frozen Foods', 'Frozen items', '#6610f2'),
        ('Condiments & Sauces', 'Sauces and condiments', '#e83e8c'),
        ('Spices & Herbs', 'Spices and herbs', '#20c997'),
        ('Bakery', 'Bread and bakery items', '#fd7e14'),
        ('Oils & Fats', 'Cooking oils and fats', '#ffc107'),
        ('Canned Goods', 'Canned and preserved items', '#adb5bd'),
        ('Paper Goods', 'Paper and disposable items', '#343a40'),
        ('Cleaning Supplies', 'Cleaning chemicals and supplies', '#6c757d'),
        ('Packaging', 'Packaging materials', '#495057'),
    ]
    
    for name, desc, color in categories_data:
        category = Category(name=name, description=desc, color=color)
        db.session.add(category)
    
    # Create storage locations
    locations_data = [
        ('Dry Storage', 'Room temperature storage', 'Room Temp'),
        ('Cold Room (Chiller)', 'Refrigerated storage (0-4°C)', 'Chiller'),
        ('Freezer', 'Frozen storage (-18°C)', 'Freezer'),
        ('Walk-in Cooler', 'Large refrigerated storage', 'Chiller'),
        ('Pantry', 'Pantry storage', 'Room Temp'),
        ('Kitchen Line', 'Kitchen line storage', 'Room Temp'),
        ('Bar', 'Bar storage area', 'Room Temp'),
        ('Bakery Storage', 'Bakery storage area', 'Room Temp'),
    ]
    
    for name, desc, temp in locations_data:
        location = StorageLocation(name=name, description=desc, temperature=temp)
        db.session.add(location)
    
    # Create units of measurement
    units_data = [
        ('Kilogram', 'kg', 'weight', 1.0, None, False),
        ('Gram', 'g', 'weight', 0.001, 1, False),  # 1kg = 1000g
        ('Liter', 'l', 'volume', 1.0, None, False),
        ('Milliliter', 'ml', 'volume', 0.001, 3, False),  # 1l = 1000ml
        ('Pieces', 'pcs', 'count', 1.0, None, False),
        ('Carton', 'ctn', 'count', 1.0, None, False),
        ('Crate', 'crate', 'count', 1.0, None, False),
        ('Dozen', 'doz', 'count', 12.0, None, False),
        ('Puncheon', 'pun', 'weight', 200.0, None, True),  # 200kg
        ('Barrel', 'barrel', 'volume', 200.0, None, True),
        ('Olive', 'olive', 'weight', 0.5, None, True),  # Local Ghanaian unit
        ('Paint Rubber', 'paint_rubber', 'weight', 25.0, None, True),  # 25kg
        ('Boli', 'boli', 'weight', 3.0, None, True),  # Bundle
        ('Tuber', 'tuber', 'count', 1.0, None, True),
        ('Bunch', 'bunch', 'count', 1.0, None, True),
        ('Head', 'head', 'count', 1.0, None, True),
        ('Cup', 'cup', 'volume', 0.25, None, True),  # 250ml
        ('Sachet', 'sachet', 'volume', 0.05, None, True),  # 50ml
    ]
    
    for name, abbr, unit_type, factor, base_id, is_ghana in units_data:
        unit = UnitOfMeasurement(
            name=name,
            abbreviation=abbr,
            unit_type=unit_type,
            conversion_factor=factor,
            base_unit_id=base_id,
            is_ghana_specific=is_ghana
        )
        db.session.add(unit)
    
    db.session.commit()
    
    # Create default branch
    branch = Branch(
        name='Main Restaurant',
        code='MAIN',
        address='Accra, Ghana',
        phone='+233 20 123 4567',
        email='info@restaurant.com.gh'
    )
    db.session.add(branch)
    db.session.commit()
    
    # Create default admin user
    admin_user = User(
        email='admin@restaurant.com',
        username='admin',
        first_name='Admin',
        last_name='User',
        phone='+233 20 123 4567',
        role='admin',
        is_active=True,
        is_verified=True,
        branch_id=branch.id
    )
    admin_user.password_hash = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYI2v8KVX0'  # password: admin123
    db.session.add(admin_user)
    
    # Create manager user
    manager_user = User(
        email='manager@restaurant.com',
        username='manager',
        first_name='Store',
        last_name='Manager',
        phone='+233 20 123 4568',
        role='manager',
        is_active=True,
        is_verified=True,
        branch_id=branch.id
    )
    manager_user.password_hash = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYI2v8KVX0'  # password: manager123
    db.session.add(manager_user)
    
    # Create staff user
    staff_user = User(
        email='staff@restaurant.com',
        username='staff',
        first_name='Kitchen',
        last_name='Staff',
        phone='+233 20 123 4569',
        role='staff',
        is_active=True,
        is_verified=True,
        branch_id=branch.id
    )
    staff_user.password_hash = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYI2v8KVX0'  # password: staff123
    db.session.add(staff_user)
    
    db.session.commit()
    
    # Create suppliers
    suppliers_data = [
        ('Farm Fresh Ghana', 'SUP001', 'John Doe', 'farmfresh@gmail.com', '+233 24 123 4567', 'Accra', 'Greater Accra', 'Net 30', 5, 'C001234567'),
        ('Golden Poultry', 'SUP002', 'Mary Smith', 'goldpoultry@gmail.com', '+233 24 234 5678', 'Kumasi', 'Ashanti', 'Net 30', 4, 'C001234568'),
        ('Sea Catch Ltd', 'SUP003', 'James Wilson', 'seacatch@gmail.com', '+233 24 345 6789', 'Tema', 'Greater Accra', 'Net 15', 5, 'C001234569'),
        ('Accra Dry Goods', 'SUP004', 'Sarah Johnson', 'accradry@gmail.com', '+233 24 456 7890', 'Accra', 'Greater Accra', 'Net 30', 4, 'C001234570'),
        ('Beverage Distributors Ghana', 'SUP005', 'Michael Brown', 'bevdist@gmail.com', '+233 24 567 8901', 'Accra', 'Greater Accra', 'Net 45', 3, 'C001234571'),
        ('Spice World Ghana', 'SUP006', 'Emily Davis', 'spiceworld@gmail.com', '+233 24 678 9012', 'Kumasi', 'Ashanti', 'Net 30', 5, 'C001234572'),
        ('Dairy Farm Ghana', 'SUP007', 'Robert Taylor', 'dairyfarm@gmail.com', '+233 24 789 0123', 'Ashaiman', 'Greater Accra', 'Net 15', 4, 'C001234573'),
        ('Bakery Supplies Co', 'SUP008', 'Lisa Anderson', 'bakerysup@gmail.com', '+233 24 890 1234', 'Accra', 'Greater Accra', 'Net 30', 4, 'C001234574'),
        ('Cleaning Supplies GH', 'SUP009', 'David Thomas', 'cleansup@gmail.com', '+233 24 901 2345', 'Tema', 'Greater Accra', 'Net 30', 3, 'C001234575'),
        ('Meat Masters', 'SUP010', 'Patricia White', 'meatmasters@gmail.com', '+233 24 012 3456', 'Kumasi', 'Ashanti', 'Net 30', 5, 'C001234576'),
    ]
    
    for name, code, contact, email, phone, city, region, terms, rating, tax_id in suppliers_data:
        supplier = Supplier(
            name=name,
            code=code,
            contact_person=contact,
            email=email,
            phone=phone,
            city=city,
            region=region,
            payment_terms=terms,
            rating=rating,
            tax_id=tax_id,
            momo_number=phone
        )
        db.session.add(supplier)
    
    db.session.commit()
    
    # Create inventory items (50+ common Ghanaian restaurant ingredients)
    inventory_data = [
        # Produce
        ('Tomatoes', 'ITM001', 'Produce', 'kg', 1, 50, 150, 8.50, 'Dry Storage', True, False, 1),
        ('Onions', 'ITM002', 'Produce', 'kg', 1, 30, 100, 6.00, 'Dry Storage', True, False, 1),
        ('Peppers (Scotch Bonnet)', 'ITM003', 'Produce', 'kg', 1, 20, 50, 15.00, 'Dry Storage', True, False, 1),
        ('Garlic', 'ITM004', 'Produce', 'kg', 1, 10, 30, 25.00, 'Dry Storage', True, False, 1),
        ('Ginger', 'ITM005', 'Produce', 'kg', 1, 10, 30, 20.00, 'Dry Storage', True, False, 1),
        ('Cabbage', 'ITM006', 'Produce', 'kg', 1, 20, 50, 5.00, 'Cold Room (Chiller)', True, True, 1),
        ('Lettuce', 'ITM007', 'Produce', 'head', 1, 15, 40, 3.00, 'Cold Room (Chiller)', True, True, 1),
        ('Carrots', 'ITM008', 'Produce', 'kg', 1, 15, 40, 8.00, 'Cold Room (Chiller)', True, True, 1),
        ('Cucumbers', 'ITM009', 'Produce', 'kg', 1, 20, 50, 6.00, 'Cold Room (Chiller)', True, True, 1),
        ('Green Beans', 'ITM010', 'Produce', 'kg', 1, 10, 30, 12.00, 'Cold Room (Chiller)', True, True, 1),
        ('Plantains', 'ITM011', 'Produce', 'kg', 1, 30, 80, 7.00, 'Dry Storage', True, False, 1),
        ('Yam', 'ITM012', 'Produce', 'kg', 1, 40, 100, 8.00, 'Dry Storage', True, False, 1),
        ('Cassava', 'ITM013', 'Produce', 'kg', 1, 40, 100, 5.00, 'Dry Storage', True, False, 1),
        ('Sweet Potatoes', 'ITM014', 'Produce', 'kg', 1, 25, 60, 7.00, 'Dry Storage', True, False, 1),
        ('Okra', 'ITM015', 'Produce', 'kg', 1, 15, 40, 10.00, 'Cold Room (Chiller)', True, True, 1),
        
        # Meat & Poultry
        ('Chicken (Whole)', 'ITM016', 'Meat & Poultry', 'kg', 1, 25, 60, 18.00, 'Cold Room (Chiller)', True, True, 2),
        ('Chicken (Breast)', 'ITM017', 'Meat & Poultry', 'kg', 1, 15, 40, 25.00, 'Cold Room (Chiller)', True, True, 2),
        ('Chicken (Drumsticks)', 'ITM018', 'Meat & Poultry', 'kg', 1, 20, 50, 20.00, 'Cold Room (Chiller)', True, True, 2),
        ('Beef (Stew)', 'ITM019', 'Meat & Poultry', 'kg', 1, 20, 50, 30.00, 'Cold Room (Chiller)', True, True, 2),
        ('Beef (Cut)', 'ITM020', 'Meat & Poultry', 'kg', 1, 15, 40, 35.00, 'Cold Room (Chiller)', True, True, 2),
        ('Goat Meat', 'ITM021', 'Meat & Poultry', 'kg', 1, 15, 40, 40.00, 'Cold Room (Chiller)', True, True, 2),
        ('Turkey', 'ITM022', 'Meat & Poultry', 'kg', 1, 10, 30, 28.00, 'Cold Room (Chiller)', True, True, 2),
        ('Pork', 'ITM023', 'Meat & Poultry', 'kg', 1, 15, 40, 25.00, 'Cold Room (Chiller)', True, True, 2),
        
        # Seafood
        ('Tilapia (Fresh)', 'ITM024', 'Seafood', 'kg', 1, 20, 50, 25.00, 'Cold Room (Chiller)', True, True, 3),
        ('Tilapia (Smoked)', 'ITM025', 'Seafood', 'kg', 1, 15, 40, 35.00, 'Dry Storage', True, False, 3),
        ('Herring (Keta)', 'ITM026', 'Seafood', 'kg', 1, 15, 40, 20.00, 'Cold Room (Chiller)', True, True, 3),
        ('Mackerel (Tuna)', 'ITM027', 'Seafood', 'kg', 1, 20, 50, 22.00, 'Cold Room (Chiller)', True, True, 3),
        ('Sardines', 'ITM028', 'Seafood', 'ctn', 1, 10, 30, 45.00, 'Dry Storage', True, False, 3),
        ('Shrimps', 'ITM029', 'Seafood', 'kg', 1, 10, 25, 45.00, 'Freezer', True, True, 3),
        ('Crayfish', 'ITM030', 'Seafood', 'kg', 1, 5, 15, 60.00, 'Dry Storage', True, False, 3),
        
        # Dairy
        ('Milk (Fresh)', 'ITM031', 'Dairy', 'liter', 1, 20, 50, 12.00, 'Cold Room (Chiller)', True, True, 4),
        ('Milk (Powdered)', 'ITM032', 'Dairy', 'kg', 1, 10, 30, 35.00, 'Dry Storage', True, False, 4),
        ('Butter', 'ITM033', 'Dairy', 'kg', 1, 5, 15, 40.00, 'Cold Room (Chiller)', True, False, 4),
        ('Cheese (Cheddar)', 'ITM034', 'Dairy', 'kg', 1, 5, 15, 50.00, 'Cold Room (Chiller)', True, False, 4),
        ('Yogurt', 'ITM035', 'Dairy', 'liter', 1, 15, 40, 15.00, 'Cold Room (Chiller)', True, True, 4),
        ('Eggs', 'ITM036', 'Dairy', 'ctn', 1, 20, 50, 25.00, 'Cold Room (Chiller)', True, False, 4),
        ('Evaporated Milk', 'ITM037', 'Dairy', 'ctn', 1, 15, 40, 20.00, 'Dry Storage', True, False, 4),
        
        # Dry Goods
        ('Jollof Rice', 'ITM038', 'Dry Goods', 'kg', 1, 50, 150, 8.00, 'Dry Storage', True, False, 1),
        ('Basmati Rice', 'ITM039', 'Dry Goods', 'kg', 1, 30, 80, 15.00, 'Dry Storage', True, False, 1),
        ('Long Grain Rice', 'ITM040', 'Dry Goods', 'kg', 1, 40, 100, 7.00, 'Dry Storage', True, False, 1),
        ('Wheat Flour', 'ITM041', 'Dry Goods', 'kg', 1, 25, 60, 8.00, 'Dry Storage', True, False, 1),
        ('Corn Flour', 'ITM042', 'Dry Goods', 'kg', 1, 20, 50, 7.00, 'Dry Storage', True, False, 1),
        ('Sugar', 'ITM043', 'Dry Goods', 'kg', 1, 30, 80, 12.00, 'Dry Storage', True, False, 1),
        ('Red Beans', 'ITM044', 'Dry Goods', 'kg', 1, 25, 60, 10.00, 'Dry Storage', True, False, 1),
        ('Black Beans (Waakye)', 'ITM045', 'Dry Goods', 'kg', 1, 20, 50, 12.00, 'Dry Storage', True, False, 1),
        ('Cowpeas (Wakye)', 'ITM046', 'Dry Goods', 'kg', 1, 20, 50, 11.00, 'Dry Storage', True, False, 1),
        ('Palm Oil', 'ITM047', 'Oils & Fats', 'liter', 1, 30, 80, 20.00, 'Dry Storage', True, False, 1),
        ('Vegetable Oil', 'ITM048', 'Oils & Fats', 'liter', 1, 30, 80, 15.00, 'Dry Storage', True, False, 1),
        
        # Spices & Herbs
        ('Thyme', 'ITM049', 'Spices & Herbs', 'kg', 1, 5, 15, 30.00, 'Dry Storage', True, False, 1),
        ('Curry Powder', 'ITM050', 'Spices & Herbs', 'kg', 1, 5, 15, 25.00, 'Dry Storage', True, False, 1),
        ('Chicken Seasoning', 'ITM051', 'Spices & Herbs', 'kg', 1, 10, 25, 20.00, 'Dry Storage', True, False, 1),
        ('Stock Cubes (Maggi)', 'ITM052', 'Condiments & Sauces', 'ctn', 1, 20, 50, 25.00, 'Dry Storage', True, False, 1),
        ('Tomato Paste', 'ITM053', 'Condiments & Sauces', 'ctn', 1, 15, 40, 30.00, 'Dry Storage', True, False, 1),
        ('Shrimp Paste', 'ITM054', 'Condiments & Sauces', 'kg', 1, 10, 25, 35.00, 'Dry Storage', True, False, 1),
        ('Soy Sauce', 'ITM055', 'Condiments & Sauces', 'liter', 1, 10, 30, 15.00, 'Dry Storage', True, False, 1),
        ('Vinegar', 'ITM056', 'Condiments & Sauces', 'liter', 1, 10, 25, 10.00, 'Dry Storage', True, False, 1),
        
        # Beverages
        ('Coca Cola', 'ITM057', 'Beverages', 'crate', 1, 20, 50, 45.00, 'Dry Storage', True, False, 1),
        ('Fanta', 'ITM058', 'Beverages', 'crate', 1, 20, 50, 45.00, 'Dry Storage', True, False, 1),
        ('Sprite', 'ITM059', 'Beverages', 'crate', 1, 20, 50, 45.00, 'Dry Storage', True, False, 1),
        ('Water (Bottled)', 'ITM060', 'Beverages', 'crate', 1, 30, 80, 20.00, 'Dry Storage', True, False, 1),
        ('Energy Drink', 'ITM061', 'Beverages', 'ctn', 1, 15, 40, 60.00, 'Dry Storage', True, False, 1),
        
        # Bakery
        ('Bread (Sliced)', 'ITM062', 'Bakery', 'loaf', 1, 20, 50, 8.00, 'Dry Storage', True, True, 1),
        ('Bread (Baguette)', 'ITM063', 'Bakery', 'pcs', 1, 15, 40, 6.00, 'Dry Storage', True, True, 1),
        ('Burger Buns', 'ITM064', 'Bakery', 'pcs', 1, 20, 50, 2.00, 'Dry Storage', True, True, 1),
        ('Hot Dog Buns', 'ITM065', 'Bakery', 'pcs', 1, 20, 50, 2.00, 'Dry Storage', True, True, 1),
        
        # Packaging
        ('Takeaway Containers', 'ITM066', 'Packaging', 'pcs', 1, 50, 200, 0.50, 'Dry Storage', True, False, 1),
        ('Paper Bags (Medium)', 'ITM067', 'Packaging', 'pcs', 1, 50, 200, 0.30, 'Dry Storage', True, False, 1),
        ('Plastic Spoons', 'ITM068', 'Packaging', 'pcs', 1, 100, 500, 0.10, 'Dry Storage', True, False, 1),
        ('Paper Napkins', 'ITM069', 'Paper Goods', 'pcs', 1, 50, 200, 0.20, 'Dry Storage', True, False, 1),
        ('Toilet Paper', 'ITM070', 'Paper Goods', 'pcs', 1, 30, 100, 3.00, 'Dry Storage', True, False, 1),
        
        # Cleaning
        ('Detergent Powder', 'ITM071', 'Cleaning Supplies', 'kg', 1, 15, 40, 15.00, 'Dry Storage', True, False, 1),
        ('Liquid Soap', 'ITM072', 'Cleaning Supplies', 'liter', 1, 20, 50, 12.00, 'Dry Storage', True, False, 1),
        ('Bleach', 'ITM073', 'Cleaning Supplies', 'liter', 1, 15, 40, 8.00, 'Dry Storage', True, False, 1),
        ('Disinfectant', 'ITM074', 'Cleaning Supplies', 'liter', 1, 10, 30, 18.00, 'Dry Storage', True, False, 1),
    ]
    
    # Get category IDs
    category_map = {c.name: c.id for c in Category.query.all()}
    location_map = {l.name: l.id for l in StorageLocation.query.all()}
    unit_map = {u.abbreviation: u.id for u in UnitOfMeasurement.query.all()}
    
    for name, code, category, unit, reorder, max, price, location, tracked, perishable, preferred_supplier in inventory_data:
        item = InventoryItem(
            name=name,
            code=code,
            category_id=category_map.get(category),
            unit_id=unit_map.get(unit),
            storage_location_id=location_map.get(location),
            reorder_level=reorder,
            maximum_level=max,
            unit_price=price,
            is_tracked=tracked,
            is_perishable=perishable,
            preferred_supplier_id=preferred_supplier,
            branch_id=branch.id
        )
        # Add some items with expiry dates
        if perishable:
            item.expiry_date = datetime.utcnow().date() + timedelta(days=random.randint(3, 30))
        
        db.session.add(item)
    
    db.session.commit()
    
    print("Default data initialized successfully!")


def create_sample_recipes():
    """Create sample Ghanaian recipes"""
    
    if db.session.query(db.exists().where(InventoryItem.name == 'Jollof Rice')).scalar():
        # Recipes already exist
        return
    
    branch = Branch.query.first()
    
    # Get item IDs
    item_map = {item.name: item.id for item in InventoryItem.query.all()}
    
    recipes_data = [
        {
            'name': 'Jollof Rice',
            'code': 'RCP001',
            'description': 'Classic Ghanaian jollof rice with tomatoes and spices',
            'category': 'Main',
            'yield_quantity': 10,
            'selling_price': 35.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Jollof Rice', 2, 'kg'),
                ('Tomatoes', 1, 'kg'),
                ('Tomato Paste', 0.5, 'kg'),
                ('Onions', 0.5, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.2, 'kg'),
                ('Vegetable Oil', 0.3, 'liter'),
                ('Chicken Stock', 1, 'liter'),
                ('Thyme', 0.02, 'kg'),
                ('Curry Powder', 0.02, 'kg'),
                ('Salt', 0.05, 'kg'),
                ('Chicken (Breast)', 1, 'kg'),
            ]
        },
        {
            'name': 'Waakye',
            'code': 'RCP002',
            'description': 'Waakye with shrimps and spaghetti',
            'category': 'Main',
            'yield_quantity': 10,
            'selling_price': 30.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Black Beans (Waakye)', 1.5, 'kg'),
                ('Rice', 1, 'kg'),
                ('Spaghetti', 0.5, 'kg'),
                ('Shrimps', 0.5, 'kg'),
                ('Tomatoes', 0.5, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Palm Oil', 0.2, 'liter'),
                ('Tomato Paste', 0.2, 'kg'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Fufu with Light Soup',
            'code': 'RCP003',
            'description': 'Traditional fufu with tomato-based light soup',
            'category': 'Main',
            'yield_quantity': 5,
            'selling_price': 25.00,
            'target_food_cost_percent': 28,
            'ingredients': [
                ('Cassava', 2, 'kg'),
                ('Plantains', 1, 'kg'),
                ('Tomatoes', 1, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Palm Oil', 0.2, 'liter'),
                ('Crayfish', 0.1, 'kg'),
                ('Shrimp Paste', 0.1, 'kg'),
                ('Tilapia (Smoked)', 0.3, 'kg'),
                ('Stock Cubes (Maggi)', 2, 'pcs'),
            ]
        },
        {
            'name': 'Fried Rice',
            'code': 'RCP004',
            'description': 'Chinese-style fried rice with vegetables and protein',
            'category': 'Main',
            'yield_quantity': 10,
            'selling_price': 35.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Basmati Rice', 2, 'kg'),
                ('Eggs', 10, 'pcs'),
                ('Chicken (Breast)', 0.5, 'kg'),
                ('Carrots', 0.3, 'kg'),
                ('Green Beans', 0.2, 'kg'),
                ('Cucumbers', 0.2, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Vegetable Oil', 0.3, 'liter'),
                ('Soy Sauce', 0.1, 'liter'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Banku with Tilapia',
            'code': 'RCP005',
            'description': 'Traditional banku with grilled tilapia',
            'category': 'Main',
            'yield_quantity': 5,
            'selling_price': 40.00,
            'target_food_cost_percent': 28,
            'ingredients': [
                ('Corn Flour', 1.5, 'kg'),
                ('Cassava', 0.5, 'kg'),
                ('Tilapia (Fresh)', 1.5, 'kg'),
                ('Tomatoes', 0.5, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Palm Oil', 0.2, 'liter'),
                ('Tomato Paste', 0.2, 'kg'),
                ('Crayfish', 0.1, 'kg'),
                ('Shrimp Paste', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Chicken Fried Rice',
            'code': 'RCP006',
            'description': 'Chicken fried rice with vegetables',
            'category': 'Main',
            'yield_quantity': 10,
            'selling_price': 40.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Long Grain Rice', 2, 'kg'),
                ('Chicken (Breast)', 1, 'kg'),
                ('Eggs', 10, 'pcs'),
                ('Carrots', 0.2, 'kg'),
                ('Green Beans', 0.2, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Vegetable Oil', 0.3, 'liter'),
                ('Soy Sauce', 0.1, 'liter'),
                ('Chicken Seasoning', 0.05, 'kg'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Beef Stew',
            'code': 'RCP007',
            'description': 'Rich beef stew with vegetables',
            'category': 'Main',
            'yield_quantity': 10,
            'selling_price': 45.00,
            'target_food_cost_percent': 32,
            'ingredients': [
                ('Beef (Stew)', 2, 'kg'),
                ('Tomatoes', 1, 'kg'),
                ('Tomato Paste', 0.5, 'kg'),
                ('Onions', 0.5, 'kg'),
                ('Carrots', 0.3, 'kg'),
                ('Potatoes', 0.5, 'kg'),
                ('Vegetable Oil', 0.3, 'liter'),
                ('Thyme', 0.02, 'kg'),
                ('Curry Powder', 0.02, 'kg'),
                ('Stock Cubes (Maggi)', 4, 'pcs'),
                ('Garlic', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Goat Light Soup',
            'code': 'RCP008',
            'description': 'Traditional goat light soup with fufu',
            'category': 'Main',
            'yield_quantity': 5,
            'selling_price': 50.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Goat Meat', 1.5, 'kg'),
                ('Tomatoes', 1, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Palm Oil', 0.2, 'liter'),
                ('Crayfish', 0.1, 'kg'),
                ('Shrimp Paste', 0.1, 'kg'),
                ('Garlic', 0.05, 'kg'),
                ('Ginger', 0.05, 'kg'),
                ('Thyme', 0.02, 'kg'),
                ('Cassava', 2, 'kg'),
            ]
        },
        {
            'name': 'Kelewele (Spiced Plantain)',
            'code': 'RCP009',
            'description': 'Spicy fried plantain cubes',
            'category': 'Side',
            'yield_quantity': 10,
            'selling_price': 20.00,
            'target_food_cost_percent': 25,
            'ingredients': [
                ('Plantains', 2, 'kg'),
                ('Vegetable Oil', 0.5, 'liter'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Onions', 0.2, 'kg'),
                ('Ginger', 0.05, 'kg'),
                ('Curry Powder', 0.02, 'kg'),
                ('Thyme', 0.01, 'kg'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Tomtom',
            'code': 'RCP010',
            'description': 'Fried ripe plantain',
            'category': 'Side',
            'yield_quantity': 10,
            'selling_price': 15.00,
            'target_food_cost_percent': 25,
            'ingredients': [
                ('Plantains', 3, 'kg'),
                ('Vegetable Oil', 0.5, 'liter'),
                ('Salt', 0.02, 'kg'),
            ]
        },
        {
            'name': 'Fried Yam',
            'code': 'RCP011',
            'description': 'Crispy fried yam chips',
            'category': 'Side',
            'yield_quantity': 10,
            'selling_price': 18.00,
            'target_food_cost_percent': 25,
            'ingredients': [
                ('Yam', 2, 'kg'),
                ('Vegetable Oil', 0.5, 'liter'),
                ('Salt', 0.02, 'kg'),
            ]
        },
        {
            'name': 'Chicken Wings (Grilled)',
            'code': 'RCP012',
            'description': 'Grilled chicken wings with sauce',
            'category': 'Appetizer',
            'yield_quantity': 10,
            'selling_price': 35.00,
            'target_food_cost_percent': 28,
            'ingredients': [
                ('Chicken (Drumsticks)', 2, 'kg'),
                ('Vegetable Oil', 0.2, 'liter'),
                ('Thyme', 0.02, 'kg'),
                ('Curry Powder', 0.02, 'kg'),
                ('Chicken Seasoning', 0.05, 'kg'),
                ('Garlic', 0.05, 'kg'),
                ('Soy Sauce', 0.1, 'liter'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Grilled Tilapia',
            'code': 'RCP013',
            'description': 'Grilled whole tilapia with spices',
            'category': 'Main',
            'yield_quantity': 5,
            'selling_price': 45.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Tilapia (Fresh)', 2, 'kg'),
                ('Tomatoes', 0.5, 'kg'),
                ('Onions', 0.3, 'kg'),
                ('Peppers (Scotch Bonnet)', 0.1, 'kg'),
                ('Palm Oil', 0.2, 'liter'),
                ('Crayfish', 0.1, 'kg'),
                ('Garlic', 0.05, 'kg'),
                ('Ginger', 0.05, 'kg'),
                ('Thyme', 0.02, 'kg'),
                ('Salt', 0.05, 'kg'),
            ]
        },
        {
            'name': 'Conti (Bread)',
            'code': 'RCP014',
            'description': 'Soft bread rolls',
            'category': 'Bakery',
            'yield_quantity': 20,
            'selling_price': 3.00,
            'target_food_cost_percent': 25,
            'ingredients': [
                ('Wheat Flour', 2, 'kg'),
                ('Sugar', 0.2, 'kg'),
                ('Butter', 0.2, 'kg'),
                ('Eggs', 4, 'pcs'),
                ('Milk (Powdered)', 0.1, 'kg'),
                ('Yeast', 0.05, 'kg'),
                ('Salt', 0.03, 'kg'),
            ]
        },
        {
            'name': 'Fruit Punch',
            'code': 'RCP015',
            'description': 'Refreshing mixed fruit drink',
            'category': 'Beverage',
            'yield_quantity': 20,
            'selling_price': 10.00,
            'target_food_cost_percent': 30,
            'ingredients': [
                ('Oranges', 3, 'kg'),
                ('Pineapple', 2, 'kg'),
                ('Watermelon', 2, 'kg'),
                ('Sugar', 0.5, 'kg'),
                ('Water (Bottled)', 5, 'liter'),
                ('Ice', 2, 'kg'),
            ]
        },
    ]
    
    # This would require creating Recipe and RecipeIngredient models
    # and importing them. For now, this is a placeholder.
    print("Sample recipes defined (implementation pending)")
