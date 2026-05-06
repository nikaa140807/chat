from flask import Flask, render_template
from flask_socketio import SocketIO, send, emit
from flask import request
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-12345'
socketio = SocketIO(app, cors_allowed_origins="*")

messages = []
active_users = {}

def get_current_time():
    return datetime.now().strftime('%H:%M:%S')

@socketio.on('connect')
def handle_connect():
    print(f'✅ Клиент подключился')

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    if sid in active_users:
        username = active_users[sid]
        del active_users[sid]
        notification = {
            'type': 'notification',
            'text': f'🔴 {username} покинул чат',
            'time': get_current_time()
        }
        emit('message', notification, broadcast=True)
        update_user_list()
    print(f'❌ Клиент отключился')

@socketio.on('register')
def handle_register(data):
    sid = request.sid
    username = data['username']
    active_users[sid] = username
    
    for msg in messages:
        emit('message', msg)
    
    notification = {
        'type': 'notification',
        'text': f'🟢 {username} присоединился к чату',
        'time': get_current_time()
    }
    emit('message', notification, broadcast=True)
    update_user_list()

@socketio.on('message')
def handle_message(data):
    """Обработка сообщений (обычных и личных)"""
    message = {
        'type': 'message',
        'user': data['user'],
        'text': data['text'],
        'time': get_current_time(),
        'to': data.get('to')
    }
    
    messages.append(message)
    
    # Личное сообщение
    if data.get('to'):
        # Отправляем только отправителю и получателю
        recipient_sid = None
        for sid, name in active_users.items():
            if name == data['to']:
                recipient_sid = sid
                break
        
        if recipient_sid:
            # Отправляем отправителю
            emit('message', message)
            # Отправляем получателю
            emit('message', message, room=recipient_sid)
        else:
            emit('message', {'type': 'notification', 'text': f'❌ Пользователь {data["to"]} не в сети', 'time': get_current_time()})
    else:
        # Публичное сообщение - всем
        emit('message', message, broadcast=True)

def update_user_list():
    users = list(active_users.values())
    emit('user_list', users, broadcast=True)

@app.route('/')
def index():
    return render_template('chat.html')

if __name__ == '__main__':
    socketio.run(app, debug=True, port=5000)