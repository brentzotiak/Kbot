from app import db
from datetime import datetime

class Business(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    business_name = db.Column(db.String(255), nullable=False)
    website_url = db.Column(db.String(255), nullable=False)
    stripe_customer_id = db.Column(db.String(255))
    subscription_tier = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Principal(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    business_id = db.Column(db.String(36), db.ForeignKey('business.id'), nullable=False)
    icp_principal = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ScrapedContent(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    business_id = db.Column(db.String(36), db.ForeignKey('business.id'), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
