import sqlite3
import os

DB_PATH = 'menu.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day_number INTEGER NOT NULL,
            day_name TEXT NOT NULL,
            food_item TEXT NOT NULL,
            item_order INTEGER NOT NULL,
            UNIQUE(day_number, item_order)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notice_text TEXT NOT NULL,
            notice_order INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def get_menu_by_day(day_number):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT food_item, item_order FROM menu 
        WHERE day_number = ? 
        ORDER BY item_order
    ''', (day_number,))
    items = cursor.fetchall()
    conn.close()
    return [item[0] for item in items]

def get_all_menus():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT day_number, day_name, food_item, item_order 
        FROM menu 
        ORDER BY day_number, item_order
    ''')
    items = cursor.fetchall()
    conn.close()
    
    menus = {}
    for day_num, day_name, food, order in items:
        if day_num not in menus:
            menus[day_num] = {'day_name': day_name, 'items': []}
        menus[day_num]['items'].append(food)
    
    return menus

def add_menu_items(day_number, day_name, food_items):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM menu WHERE day_number = ?', (day_number,))
    
    for idx, item in enumerate(food_items, 1):
        cursor.execute('''
            INSERT INTO menu (day_number, day_name, food_item, item_order)
            VALUES (?, ?, ?, ?)
        ''', (day_number, day_name, item, idx))
    
    conn.commit()
    conn.close()

def delete_menu_items(day_number, item_numbers):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT food_item, item_order FROM menu 
        WHERE day_number = ? 
        ORDER BY item_order
    ''', (day_number,))
    items = cursor.fetchall()
    
    remaining_items = [item[0] for idx, item in enumerate(items, 1) if idx not in item_numbers]
    
    cursor.execute('DELETE FROM menu WHERE day_number = ?', (day_number,))
    
    for idx, item in enumerate(remaining_items, 1):
        cursor.execute('''
            SELECT day_name FROM menu WHERE day_number = ? LIMIT 1
        ''', (day_number,))
        result = cursor.fetchone()
        day_name = result[0] if result else ''
        
        cursor.execute('''
            INSERT INTO menu (day_number, day_name, food_item, item_order)
            VALUES (?, ?, ?, ?)
        ''', (day_number, day_name, item, idx))
    
    conn.commit()
    conn.close()

# Notice functions
def get_all_notices():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, notice_text, notice_order FROM notices
        ORDER BY notice_order
    ''')
    items = cursor.fetchall()
    conn.close()
    return [{'id': item[0], 'text': item[1], 'order': item[2]} for item in items]

def add_notice(notice_text):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get the next order number
    cursor.execute('SELECT MAX(notice_order) FROM notices')
    result = cursor.fetchone()
    next_order = (result[0] or 0) + 1
    
    cursor.execute('''
        INSERT INTO notices (notice_text, notice_order)
        VALUES (?, ?)
    ''', (notice_text, next_order))
    
    conn.commit()
    conn.close()

def delete_notice(notice_id):
    """Delete notice by ID"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM notices WHERE id = ?', (notice_id,))
    
    conn.commit()
    conn.close()
    return True

def delete_notice_by_number(notice_number):
    """Delete notice by position number"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get all notices
    cursor.execute('SELECT id, notice_text FROM notices ORDER BY notice_order')
    notices = cursor.fetchall()
    
    if notice_number < 1 or notice_number > len(notices):
        conn.close()
        return False
    
    # Delete the specific notice by ID
    notice_id = notices[notice_number - 1][0]
    cursor.execute('DELETE FROM notices WHERE id = ?', (notice_id,))
    
    conn.commit()
    conn.close()
    return True

def clear_all_notices():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM notices')
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully!")
