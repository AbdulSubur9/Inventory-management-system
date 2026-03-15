"""
Unit tests for the Restaurant Inventory Management System
"""

import pytest
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.models import db, User, InventoryItem, Category, Supplier, Transaction


@pytest.fixture
def app():
    """Create and configure a test app instance"""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create a test client"""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create a test CLI runner"""
    return app.test_cli_runner()


class TestConfig:
    """Test configuration"""
    
    def test_app_creation(self, app):
        """Test app is created"""
        assert app is not None
        assert app.config['TESTING'] is True
    
    def test_database_config(self, app):
        """Test database configuration"""
        assert 'sqlite:///:memory:' in app.config['SQLALCHEMY_DATABASE_URI']


class TestModels:
    """Test database models"""
    
    def test_create_user(self, app):
        """Test user creation"""
        with app.app_context():
            user = User(
                email='test@example.com',
                username='testuser',
                first_name='Test',
                last_name='User',
                password_hash='hashed_password',
                role='staff'
            )
            db.session.add(user)
            db.session.commit()
            
            assert user.id is not None
            assert user.email == 'test@example.com'
            assert user.is_active is True
    
    def test_create_category(self, app):
        """Test category creation"""
        with app.app_context():
            category = Category(
                name='Test Category',
                description='Test Description',
                color='#ff0000'
            )
            db.session.add(category)
            db.session.commit()
            
            assert category.id is not None
            assert category.name == 'Test Category'
    
    def test_create_inventory_item(self, app):
        """Test inventory item creation"""
        with app.app_context():
            # Create category first
            category = Category(name='Produce')
            db.session.add(category)
            db.session.commit()
            
            item = InventoryItem(
                name='Tomatoes',
                code='ITM001',
                category_id=category.id,
                current_quantity=100,
                unit_price=10.00,
                reorder_level=20,
                maximum_level=200
            )
            db.session.add(item)
            db.session.commit()
            
            assert item.id is not None
            assert item.name == 'Tomatoes'
            assert item.total_value == 1000.00
    
    def test_item_low_stock(self, app):
        """Test low stock detection"""
        with app.app_context():
            category = Category(name='Produce')
            db.session.add(category)
            db.session.commit()
            
            item = InventoryItem(
                name='Test Item',
                category_id=category.id,
                current_quantity=10,
                reorder_level=20,
                unit_price=5.00
            )
            db.session.add(item)
            db.session.commit()
            
            assert item.is_low_stock is True
            assert item.current_quantity <= item.reorder_level
    
    def test_item_not_low_stock(self, app):
        """Test item is not low stock"""
        with app.app_context():
            category = Category(name='Produce')
            db.session.add(category)
            db.session.commit()
            
            item = InventoryItem(
                name='Test Item',
                category_id=category.id,
                current_quantity=50,
                reorder_level=20,
                unit_price=5.00
            )
            db.session.add(item)
            db.session.commit()
            
            assert item.is_low_stock is False


class TestAuth:
    """Test authentication"""
    
    def test_login_page(self, client):
        """Test login page loads"""
        response = client.get('/auth/login')
        assert response.status_code == 200
        assert b'Login' in response.data
    
    def test_login_success(self, app, client):
        """Test successful login"""
        with app.app_context():
            # Create test user
            user = User(
                email='admin@test.com',
                username='admin',
                first_name='Admin',
                last_name='User',
                password_hash='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYI2v8KVX0',  # password: admin123
                role='admin'
            )
            db.session.add(user)
            db.session.commit()
            
            response = client.post('/auth/login', data={
                'email': 'admin@test.com',
                'password': 'admin123'
            }, follow_redirects=True)
            
            assert response.status_code == 200


class TestInventory:
    """Test inventory functionality"""
    
    def test_inventory_list(self, app, client):
        """Test inventory list page"""
        with app.app_context():
            # Create test data
            category = Category(name='Produce')
            db.session.add(category)
            db.session.commit()
            
            item = InventoryItem(
                name='Tomatoes',
                code='ITM001',
                category_id=category.id,
                current_quantity=100,
                unit_price=10.00
            )
            db.session.add(item)
            db.session.commit()
        
        response = client.get('/inventory/')
        assert response.status_code in [200, 302]  # 302 if redirect to login
    
    def test_create_inventory_item(self, app, client):
        """Test creating inventory item via form"""
        with app.app_context():
            # Create required data
            category = Category(name='Produce')
            db.session.add(category)
            db.session.commit()
        
        # This would require authentication
        # Test would need to be expanded with proper login


class TestGhanaTax:
    """Test Ghana-specific tax calculations"""
    
    def test_vat_calculation(self):
        """Test VAT calculation"""
        from config import calculate_ghana_tax
        
        result = calculate_ghana_tax(100)
        
        assert result['subtotal'] == 100
        assert result['vat'] == 15  # 15%
        assert result['nhil'] == 2.5  # 2.5%
        assert result['getfund'] == 2  # 2%
        assert result['covid_levy'] == 1  # 1%
        assert result['total'] == 120.5  # Total with 20.5% tax
    
    def test_format_ghs(self):
        """Test Ghana Cedis formatting"""
        from app.utils.filters import format_ghs
        
        assert format_ghs(100) == '₵100.00'
        assert format_ghs(1234.56) == '₵1,234.56'
        assert format_ghs(None) == '₵0.00'


class TestAPI:
    """Test API endpoints"""
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get('/api/health')
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
