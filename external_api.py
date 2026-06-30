from flask import Flask, request, jsonify
from prometheus_client import Counter, Histogram, generate_latest, REGISTRY
import time
import random

app = Flask(__name__)

# Метрики
REQUEST_COUNT = Counter('external_api_requests_total', 'Total requests', ['endpoint', 'status'])
REQUEST_DURATION = Histogram('external_api_duration_seconds', 'Request duration', ['endpoint'])

@app.before_request
def before_request():
    request.start_time = time.time()

@app.after_request
def after_request(response):
    if hasattr(request, 'start_time'):
        duration = time.time() - request.start_time
        REQUEST_DURATION.labels(endpoint=request.path).observe(duration)
        REQUEST_COUNT.labels(endpoint=request.path, status=response.status_code).inc()
    return response

@app.route('/metrics', methods=['GET'])
def metrics():
    return generate_latest(REGISTRY), 200, {'Content-Type': 'text/plain; charset=utf-8'}

@app.route('/verify-user', methods=['POST'])
def verify_user():
    data = request.json
    email = data.get('email')
    phone = data.get('phone')
    
    # Проверка обязательных полей
    if not email or not phone:
        return jsonify({'error': 'Email and phone required'}), 400
    
    # Фейковая проверка: email должен содержать '@', телефон должен быть > 10 цифр
    if '@' not in email:
        return jsonify({'error': 'Invalid email format'}), 400
    
    if len(phone) < 10 or not phone.isdigit():
        return jsonify({'error': 'Invalid phone number'}), 400
    
    # Имитация задержки (50-200ms)
    time.sleep(random.uniform(0.05, 0.2))
    
    return jsonify({'status': 'verified'}), 200

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)