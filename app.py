from flask import Flask, request, jsonify
import jwt
import requests
from datetime import datetime, timedelta
from prometheus_client import Counter, Histogram, generate_latest, REGISTRY
import time
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'

# Конфиг внешнего API
EXTERNAL_API_URL = os.getenv('EXTERNAL_API_URL', 'http://external-api:5001')

# Метрики Prometheus
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])

# Метрики для внешнего API
EXTERNAL_API_REQUESTS = Counter('external_api_requests_total', 'Total requests to external API', ['endpoint', 'status'])
EXTERNAL_API_DURATION = Histogram('external_api_duration_seconds', 'External API request duration', ['endpoint'])

# Хранилище пользователей
users = {}

@app.before_request
def before_request():
    request.start_time = time.time()

@app.after_request
def after_request(response):
    if hasattr(request, 'start_time'):
        duration = time.time() - request.start_time
        endpoint = request.endpoint if request.endpoint else request.path
        REQUEST_DURATION.labels(method=request.method, endpoint=endpoint).observe(duration)
        REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, status=response.status_code).inc()
    return response

@app.route('/metrics', methods=['GET'])
def metrics():
    return generate_latest(REGISTRY), 200, {'Content-Type': 'text/plain; charset=utf-8'}

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    phone = data.get('phone')
    first_name = data.get('first_name')
    last_name = data.get('last_name')
    
    # Проверка обязательных полей
    if not all([username, password, email, phone, first_name, last_name]):
        return jsonify({'error': 'Missing fields'}), 400
    
    if username in users:
        return jsonify({'error': 'User exists'}), 400
    
    # ---- ВЫЗОВ ВНЕШНЕГО API ----
    try:
        start_time = time.time()
        response = requests.post(
            f"{EXTERNAL_API_URL}/verify-user",
            json={"email": email, "phone": phone},
            timeout=5
        )
        duration = time.time() - start_time
        EXTERNAL_API_DURATION.labels(endpoint='/verify-user').observe(duration)
        EXTERNAL_API_REQUESTS.labels(endpoint='/verify-user', status=response.status_code).inc()
        
        if response.status_code != 200:
            return jsonify({'error': 'User verification failed'}), 400
            
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'External API error: {str(e)}'}), 503
    
    # ---- СОХРАНЕНИЕ ПОЛЬЗОВАТЕЛЯ ----
    users[username] = {
        'password': password,
        'email': email,
        'phone': phone,
        'first_name': first_name,
        'last_name': last_name
    }
    
    return jsonify({'message': 'Registered'}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    user = users.get(username)
    if not user or user['password'] != password:
        return jsonify({'error': 'Invalid credentials'}), 401
    
    token = jwt.encode(
        {'username': username, 'exp': datetime.utcnow() + timedelta(hours=1)},
        app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    
    return jsonify({'token': token}), 200

@app.route('/user', methods=['GET'])
def get_user():
    token = request.headers.get('Authorization')
    
    if not token or not token.startswith('Bearer '):
        return jsonify({'error': 'Missing or invalid token format'}), 401
    
    token = token.split(' ')[1]
    
    try:
        data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        username = data['username']
        user = users.get(username)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'first_name': user['first_name'],
            'last_name': user['last_name'],
            'email': user['email'],
            'phone': user['phone']
        }), 200
        
    except jwt.ExpiredSignatureError:
        return jsonify({'error': 'Token expired'}), 401
    except jwt.InvalidTokenError:
        return jsonify({'error': 'Invalid token'}), 401

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)