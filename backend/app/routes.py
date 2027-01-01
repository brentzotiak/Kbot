from flask import Blueprint, request, jsonify, current_app
import threading
import os
from app.scraper import scrape_website
from app import db
from app.models import Business, Principal
import jwt
import datetime
import uuid
import bcrypt
from functools import wraps

bp = Blueprint('api', __name__, url_prefix='/api')

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                pass
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        try:
            secret = current_app.config['JWT_SECRET_KEY']
            data = jwt.decode(token, secret, algorithms=["HS256"])
            current_business = Business.query.get(data['business_id'])
            if not current_business:
                return jsonify({'message': 'Business not found'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token is invalid!'}), 401
        return f(current_business, *args, **kwargs)
    return decorated

def trigger_scrape(business_id, url):
    def task():
        from app import db
        from app.models import ScrapedContent
        import uuid
        api_key = os.environ.get('JINA_API_KEY')
        content = scrape_website(url, api_key)
        if content is not None:
            with current_app.app_context():
                scraped = ScrapedContent(
                    id=str(uuid.uuid4()),
                    business_id=business_id,
                    url=url,
                    content=content
                )
                db.session.add(scraped)
                db.session.commit()
        else:
            print(f"Scraping failed for {url}")
    thread = threading.Thread(target=task)
    thread.start()

@bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@bp.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    required = ['email', 'password', 'business_name', 'website_url']
    if not all(k in data for k in required):
        return jsonify({'message': 'Missing required fields'}), 400
    
    existing = Business.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({'message': 'Email already registered'}), 400
    
    hashed = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt())
    business = Business(
        id=str(uuid.uuid4()),
        email=data['email'],
        password_hash=hashed.decode('utf-8'),
        business_name=data['business_name'],
        website_url=data['website_url']
    )
    db.session.add(business)
    db.session.commit()

    # Create a principal placeholder (to be filled later with ICP)
    principal = Principal(
        id=str(uuid.uuid4()),
        business_id=business.id,
        icp_principal=''
    )
    db.session.add(principal)
    db.session.commit()

    # Trigger website scraping in background
    trigger_scrape(business.id, business.website_url)

    # Generate JWT token
    token = jwt.encode({
        'business_id': business.id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    if isinstance(token, bytes):
        token = token.decode('utf-8')
    
    return jsonify({
        'token': token,
        'business': {
            'id': business.id,
            'email': business.email,
            'business_name': business.business_name,
            'website_url': business.website_url
        }
    }), 201

@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'message': 'Missing email or password'}), 400
    
    business = Business.query.filter_by(email=data['email']).first()
    if not business:
        return jsonify({'message': 'Invalid credentials'}), 401
    
    if not bcrypt.checkpw(data['password'].encode('utf-8'), business.password_hash.encode('utf-8')):
        return jsonify({'message': 'Invalid credentials'}), 401
    
    token = jwt.encode({
        'business_id': business.id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    if isinstance(token, bytes):
        token = token.decode('utf-8')
    
    return jsonify({
        'token': token,
        'business': {
            'id': business.id,
            'email': business.email,
            'business_name': business.business_name,
            'website_url': business.website_url
        }
    })

@bp.route('/me', methods=['GET'])
@token_required
def get_current_business(current_business):
    return jsonify({
        'id': current_business.id,
        'email': current_business.email,
        'business_name': current_business.business_name,
        'website_url': current_business.website_url
    })

@bp.route('/widget/config', methods=['GET'])
@token_required
def widget_config(current_business):
    # TODO: retrieve from ICP canister
    return jsonify({
        'primary_color': '#0066cc',
        'greeting': 'Hi! How can we help?',
        'position': 'bottom-right'
    })

@bp.route('/process_message', methods=['POST'])
@token_required
def process_message(current_business):
    data = request.get_json()
    message = data.get('message', '')
    # TODO: call ICP canister
    return jsonify({
        'answer': f'KBOT received: {message} (this is a stub)',
        'escalated': False
    })

@bp.route('/scrape', methods=['POST'])
@token_required
def scrape_website_endpoint(current_business):
    data = request.get_json()
    url = data.get('url', current_business.website_url)
    # trigger async
    trigger_scrape(current_business.id, url)
    return jsonify({'message': 'Scraping started'}), 202

@bp.route('/dashboard/stats', methods=['GET'])
@token_required
def dashboard_stats(current_business):
    # TODO: real stats
    return jsonify({
        'messages_this_month': 1234,
        'resolved_automatically': 89,
        'escalated': 11,
        'avg_response_time': 0.5
    })
