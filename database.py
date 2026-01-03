import sqlite3
from datetime import datetime
import os

# Путь к файлу базы данных
DB_PATH = "purchases.db"

def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Создание таблицы покупок, если она не существует
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            product_name TEXT NOT NULL,
            purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Создание таблицы неподтвержденных платежей, если она не существует
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pending_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            product_name TEXT NOT NULL,
            payment_code TEXT NOT NULL,
            payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def add_pending_payment(user_id, product_id, product_name, payment_code):
    """Добавление записи о неподтвержденной покупке в базу данных"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO pending_payments (user_id, product_id, product_name, payment_code, payment_date)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, product_id, product_name, payment_code, datetime.now()))
    
    conn.commit()
    conn.close()

def get_pending_payment_by_code(payment_code):
    """Получение информации о неподтвержденной покупке по коду платежа"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, user_id, product_id, product_name FROM pending_payments
        WHERE payment_code = ?
    ''', (payment_code,))
    
    payment = cursor.fetchone()
    conn.close()
    
    return payment

def confirm_payment(payment_id):
    """Подтверждение платежа и перенос в историю покупок"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Получаем информацию о платеже
    cursor.execute('''
        SELECT user_id, product_id, product_name FROM pending_payments
        WHERE id = ?
    ''', (payment_id,))
    
    payment = cursor.fetchone()
    
    if payment:
        user_id, product_id, product_name = payment
        
        # Добавляем в историю покупок
        cursor.execute('''
            INSERT INTO purchases (user_id, product_id, product_name, purchase_date)
            VALUES (?, ?, ?, ?)
        ''', (user_id, product_id, product_name, datetime.now()))
        
        # Удаляем из ожидающих подтверждения
        cursor.execute('''
            DELETE FROM pending_payments WHERE id = ?
        ''', (payment_id,))
        
        conn.commit()
    
    conn.close()
    
    return payment is not None

def add_purchase(user_id, product_id, product_name):
    """Добавление записи о покупке в базу данных"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO purchases (user_id, product_id, product_name, purchase_date)
        VALUES (?, ?, ?, ?)
    ''', (user_id, product_id, product_name, datetime.now()))
    
    conn.commit()
    conn.close()

def get_user_purchases(user_id):
    """Получение истории покупок пользователя"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT product_name, purchase_date FROM purchases
        WHERE user_id = ?
        ORDER BY purchase_date DESC
    ''', (user_id,))
    
    purchases = cursor.fetchall()
    conn.close()
    
    return purchases

def user_has_purchases(user_id):
    """Проверка, есть ли у пользователя покупки"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT COUNT(*) FROM purchases WHERE user_id = ?
    ''', (user_id,))
    
    count = cursor.fetchone()[0]
    conn.close()
    
    return count > 0