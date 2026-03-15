"""
Authentication forms
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from app.models import User


class LoginForm(FlaskForm):
    """Login form"""
    email = StringField('Email', validators=[
        DataRequired(),
        Email()
    ])
    password = PasswordField('Password', validators=[
        DataRequired()
    ])
    remember_me = BooleanField('Remember Me')


class RegistrationForm(FlaskForm):
    """Registration form"""
    email = StringField('Email', validators=[
        DataRequired(),
        Email()
    ])
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=80)
    ])
    first_name = StringField('First Name', validators=[
        DataRequired(),
        Length(max=50)
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(),
        Length(max=50)
    ])
    phone = StringField('Phone Number', validators=[
        Length(max=20)
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6)
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password')
    ])
    role = SelectField('Role', choices=[
        ('staff', 'Staff'),
        ('manager', 'Manager'),
        ('admin', 'Admin')
    ], validators=[
        DataRequired()
    ])
    branch_id = SelectField('Branch', coerce=int, validators=[
        DataRequired()
    ])
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email is already registered.')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username is already taken.')


class ProfileForm(FlaskForm):
    """Profile form"""
    email = StringField('Email', validators=[
        DataRequired(),
        Email()
    ])
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=80)
    ])
    first_name = StringField('First Name', validators=[
        DataRequired(),
        Length(max=50)
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(),
        Length(max=50)
    ])
    phone = StringField('Phone Number', validators=[
        Length(max=20)
    ])
    new_password = PasswordField('New Password')
    confirm_password = PasswordField('Confirm New Password', validators=[
        EqualTo('new_password')
    ])


class ChangePasswordForm(FlaskForm):
    """Change password form"""
    current_password = PasswordField('Current Password', validators=[
        DataRequired()
    ])
    new_password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=6)
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        DataRequired(),
        EqualTo('new_password')
    ])
