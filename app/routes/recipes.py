"""
Recipe management routes
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime
from app.models import db, Recipe, RecipeIngredient, RecipeUsage, InventoryItem, Transaction, TransactionType

recipes_bp = Blueprint('recipes', __name__)


@recipes_bp.route('/')
@login_required
def index():
    """Recipes list"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    
    query = Recipe.query.filter(Recipe.is_active == True)
    
    if search:
        query = query.filter(
            Recipe.name.ilike(f'%{search}%') | Recipe.code.ilike(f'%{search}%')
        )
    
    if category:
        query = query.filter(Recipe.category == category)
    
    query = query.order_by(Recipe.name)
    recipes = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template(
        'recipes/index.html',
        recipes=recipes,
        search=search,
        selected_category=category
    )


@recipes_bp.route('/<int:recipe_id>')
@login_required
def view(recipe_id):
    """View recipe details"""
    recipe = Recipe.query.get_or_404(recipe_id)
    
    # Get recent usage
    recent_usage = RecipeUsage.query.filter_by(
        recipe_id=recipe_id
    ).order_by(RecipeUsage.usage_date.desc()).limit(30).all()
    
    # Calculate average usage
    total_portions = sum(u.portions_served for u in recent_usage) if recent_usage else 0
    
    return render_template(
        'recipes/view.html',
        recipe=recipe,
        recent_usage=recent_usage,
        total_portions=total_portions
    )


@recipes_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create new recipe"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('recipes.index'))
    
    if request.method == 'POST':
        # Generate recipe code
        last_recipe = Recipe.query.order_by(Recipe.id.desc()).first()
        next_id = (last_recipe.id + 1) if last_recipe else 1
        code = f"RCP{next_id:03d}"
        
        recipe = Recipe(
            name=request.form.get('name'),
            code=code,
            description=request.form.get('description'),
            category=request.form.get('category'),
            yield_quantity=float(request.form.get('yield_quantity', 1)),
            yield_unit=request.form.get('yield_unit', 'portion'),
            selling_price=float(request.form.get('selling_price', 0)),
            target_food_cost_percent=float(request.form.get('target_food_cost_percent', 30)),
            is_active=True,
            is_available=True
        )
        
        db.session.add(recipe)
        db.session.commit()
        
        flash(f'Recipe "{recipe.name}" created! Add ingredients to complete.', 'success')
        return redirect(url_for('recipes.edit', recipe_id=recipe.id))
    
    return render_template('recipes/create.html')


@recipes_bp.route('/<int:recipe_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(recipe_id):
    """Edit recipe"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('recipes.index'))
    
    recipe = Recipe.query.get_or_404(recipe_id)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_recipe':
            recipe.name = request.form.get('name')
            recipe.description = request.form.get('description')
            recipe.category = request.form.get('category')
            recipe.yield_quantity = float(request.form.get('yield_quantity', 1))
            recipe.yield_unit = request.form.get('yield_unit', 'portion')
            recipe.selling_price = float(request.form.get('selling_price', 0))
            recipe.target_food_cost_percent = float(request.form.get('target_food_cost_percent', 30))
            recipe.is_available = request.form.get('is_available') == 'on'
            db.session.commit()
            flash('Recipe updated!', 'success')
        
        elif action == 'add_ingredient':
            item_id = request.form.get('item_id', type=int)
            quantity = float(request.form.get('quantity'))
            
            ingredient = RecipeIngredient(
                recipe_id=recipe.id,
                item_id=item_id,
                quantity=quantity,
                notes=request.form.get('notes'),
                is_optional=request.form.get('is_optional') == 'on'
            )
            
            db.session.add(ingredient)
            db.session.commit()
            flash('Ingredient added!', 'success')
        
        elif action == 'remove_ingredient':
            ingredient_id = request.form.get('ingredient_id', type=int)
            ingredient = RecipeIngredient.query.get(ingredient_id)
            if ingredient:
                db.session.delete(ingredient)
                db.session.commit()
                flash('Ingredient removed!', 'success')
        
        return redirect(url_for('recipes.edit', recipe_id=recipe_id))
    
    # Get available inventory items
    available_items = InventoryItem.query.filter_by(is_active=True).order_by(InventoryItem.name).all()
    
    return render_template(
        'recipes/edit.html',
        recipe=recipe,
        available_items=available_items
    )


@recipes_bp.route('/<int:recipe_id>/record-usage', methods=['GET', 'POST'])
@login_required
def record_usage(recipe_id):
    """Record recipe usage"""
    recipe = Recipe.query.get_or_404(recipe_id)
    
    if request.method == 'POST':
        portions = float(request.form.get('portions', 0))
        usage_date = datetime.strptime(request.form.get('usage_date'), '%Y-%m-%d').date()
        shift = request.form.get('shift')
        notes = request.form.get('notes')
        
        # Create usage record
        usage = RecipeUsage(
            recipe_id=recipe.id,
            portions_served=portions,
            usage_date=usage_date,
            shift=shift,
            notes=notes,
            recorded_by=current_user.id
        )
        
        total_qty_used = 0
        
        # Calculate and deduct ingredients
        for ingredient in recipe.ingredients:
            qty_used = ingredient.quantity * portions
            total_qty_used += qty_used
            
            # Update inventory
            item = ingredient.item
            item.current_quantity -= qty_used
            
            # Create transaction
            trans = Transaction(
                item_id=item.id,
                transaction_type=TransactionType.USAGE.value,
                quantity=-qty_used,
                unit_price=item.unit_price,
                total_amount=qty_used * float(item.unit_price or 0),
                reference_number=f"Recipe: {recipe.name}",
                performed_by=current_user.id
            )
            db.session.add(trans)
        
        usage.quantity_used = total_qty_used
        db.session.add(usage)
        db.session.commit()
        
        flash(f'Usage recorded: {portions} portions of {recipe.name}', 'success')
        return redirect(url_for('recipes.view', recipe_id=recipe_id))
    
    return render_template('recipes/record_usage.html', recipe=recipe)


@recipes_bp.route('/<int:recipe_id>/toggle-active', methods=['POST'])
@login_required
def toggle_active(recipe_id):
    """Toggle recipe active status"""
    if not current_user.can_edit():
        flash('Access denied. Manager permission required.', 'danger')
        return redirect(url_for('recipes.index'))
    
    recipe = Recipe.query.get_or_404(recipe_id)
    recipe.is_active = not recipe.is_active
    db.session.commit()
    
    status = 'activated' if recipe.is_active else 'deactivated'
    flash(f'Recipe {status}.', 'success')
    return redirect(url_for('recipes.index'))


@recipes_bp.route('/<int:recipe_id>/toggle-available', methods=['POST'])
@login_required
def toggle_available(recipe_id):
    """Toggle recipe available for sale"""
    recipe = Recipe.query.get_or_404(recipe_id)
    recipe.is_available = not recipe.is_available
    db.session.commit()
    
    status = 'available' if recipe.is_available else 'unavailable'
    flash(f'Recipe marked as {status}.', 'success')
    return redirect(url_for('recipes.view', recipe_id=recipe_id))
