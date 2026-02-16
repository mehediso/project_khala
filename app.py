from flask import Flask, render_template, jsonify, request
from datetime import datetime
import database
import subprocess
import os
import sys
import atexit

app = Flask(__name__)

# Bot process holder
bot_process = None

BANGLA_DAYS = {
    0: 'শনিবার',
    1: 'রবিবার',
    2: 'সোমবার',
    3: 'মঙ্গলবার',
    4: 'বুধবার',
    5: 'বৃহস্পতিবার',
    6: 'শুক্রবার'
}

BANGLA_MONTHS = {
    1: 'জানুয়ারি',
    2: 'ফেব্রুয়ারি',
    3: 'মার্চ',
    4: 'এপ্রিল',
    5: 'মে',
    6: 'জুন',
    7: 'জুলাই',
    8: 'আগস্ট',
    9: 'সেপ্টেম্বর',
    10: 'অক্টোবর',
    11: 'নভেম্বর',
    12: 'ডিসেম্বর'
}

BANGLA_DIGITS = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')

def get_bangla_date():
    now = datetime.now()
    day = str(now.day).translate(BANGLA_DIGITS)
    month = BANGLA_MONTHS[now.month]
    year = str(now.year).translate(BANGLA_DIGITS)
    
    weekday = now.weekday()
    day_number = (weekday + 2) % 7
    day_name = BANGLA_DAYS[day_number]
    
    return {
        'date': f"{day} {month} {year}",
        'day': day_name,
        'day_number': day_number
    }

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/api/today')
def get_today():
    bangla_date = get_bangla_date()
    menu_items = database.get_menu_by_day(bangla_date['day_number'])
    
    return jsonify({
        'date': bangla_date['date'],
        'day': bangla_date['day'],
        'day_number': bangla_date['day_number'],
        'menu': menu_items
    })

@app.route('/api/menu/<int:day_number>')
def get_menu(day_number):
    if day_number < 0 or day_number > 6:
        return jsonify({'error': 'Invalid day number'}), 400
    
    menu_items = database.get_menu_by_day(day_number)
    day_name = BANGLA_DAYS[day_number]
    
    return jsonify({
        'day_number': day_number,
        'day': day_name,
        'menu': menu_items
    })

@app.route('/api/menu/all')
def get_all_menus():
    menus = database.get_all_menus()
    result = []
    
    for day_num in range(7):
        if day_num in menus:
            result.append({
                'day_number': day_num,
                'day': BANGLA_DAYS[day_num],
                'menu': menus[day_num]['items']
            })
        else:
            result.append({
                'day_number': day_num,
                'day': BANGLA_DAYS[day_num],
                'menu': []
            })
    
    return jsonify(result)

@app.route('/api/notices')
def get_notices():
    notices = database.get_all_notices()
    return jsonify(notices)

def start_bot():
    """Start the Telegram bot as a subprocess"""
    global bot_process
    bot_path = os.path.join(os.path.dirname(__file__), 'bot.py')
    
    try:
        bot_process = subprocess.Popen(
            [sys.executable, bot_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print(f"Telegram bot started (PID: {bot_process.pid})")
    except Exception as e:
        print(f"Failed to start bot: {e}")

def stop_bot():
    """Stop the Telegram bot"""
    global bot_process
    if bot_process:
        bot_process.terminate()
        bot_process.wait()
        print("Telegram bot stopped")

if __name__ == '__main__':
    print("=" * 50)
    print("Starting Ajker Mula Menu System")
    print("=" * 50)
    
    # Initialize database
    database.init_db()
    print("Database initialized")
    
    # Start Telegram bot
    start_bot()
    
    # Register cleanup function
    atexit.register(stop_bot)
    
    # Start Flask app
    print("Starting Flask web server on http://localhost:9009")
    print("=" * 50)
    
    try:
        app.run(debug=True, host='0.0.0.0', port=9009, use_reloader=False)
    except KeyboardInterrupt:
        print("\nShutting down...")
        stop_bot()
