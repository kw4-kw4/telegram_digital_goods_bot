import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from config import BOT_TOKEN, PRODUCTS, ADMIN_ID
from database import init_db, add_purchase, get_user_purchases, user_has_purchases, add_pending_payment, get_pending_payment_by_code, confirm_payment
import database

# Включаем логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)
import random
import string

# Главное меню
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отправляет приветственное сообщение с главным меню"""
    keyboard = [
        [InlineKeyboardButton("Товары", callback_data='products')],
        [InlineKeyboardButton("История покупок", callback_data='purchase_history')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        'Добро пожаловать в магазин цифровых товаров!',
        reply_markup=reply_markup
    )

# Генерация уникального кода платежа
def generate_payment_code(length=8):
    """Генерирует уникальный код платежа"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

# Обработчик нажатий на кнопки
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    if query.data == 'products':
        await show_products(query, context)
    elif query.data == 'purchase_history':
        await show_purchase_history(query, context)
    elif query.data == 'back_to_main':
        await start_from_callback(query, context)
    elif query.data.startswith('product_'):
        product_id = query.data.split('_')[1]
        await show_product_details(query, context, product_id)
    elif query.data.startswith('buy_'):
        product_id = query.data.split('_')[1]
        await process_purchase(query, context, product_id)
    elif query.data.startswith('paid_'):
        payment_code = query.data.split('_')[1]
        await process_payment_confirmation(query, context, payment_code)
    elif query.data == 'back_to_products':
        await show_products(query, context)

# Показать список товаров
async def show_products(query, context) -> None:
    keyboard = []
    
    # Добавляем кнопки для всех товаров из конфигурации
    for product_id, product_info in PRODUCTS.items():
        keyboard.append([InlineKeyboardButton(product_info["name"], callback_data=f'product_{product_id}')])
    
    keyboard.append([InlineKeyboardButton("Назад", callback_data='back_to_main')])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        'Выберите товар:',
        reply_markup=reply_markup
    )

# Показать детали товара
async def show_product_details(query, context, product_id) -> None:
    product = PRODUCTS.get(product_id)
    if not product:
        await query.edit_message_text('Товар не найден')
        return
    
    keyboard = [
        [InlineKeyboardButton("Купить", callback_data=f'buy_{product_id}')],
        [InlineKeyboardButton("Назад", callback_data='back_to_products')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    message_text = f"*{product['name']}*\n\n{product['description']}"
    
    await query.edit_message_text(
        message_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# Обработать покупку
async def process_purchase(query, context, product_id) -> None:
    product = PRODUCTS.get(product_id)
    if not product:
        await query.edit_message_text('Товар не найден')
        return
    
    # Генерируем уникальный код платежа
    payment_code = generate_payment_code()
    
    # Сохраняем информацию о платеже в базу данных
    user_id = query.from_user.id
    add_pending_payment(user_id, product_id, product["name"], payment_code)
    
    message_text = f"Вы выбрали: *{product['name']}*\n\n"
    message_text += f"Стоимость: {product['price']}\n\n"
    message_text += f"Уникальный код платежа: `{payment_code}`\n\n"
    message_text += f"При оплате обязательно укажите этот код в комментарии к переводу.\n\n"
    message_text += f"[Оплатить]({product['payment_link']})"
    
    # Добавляем кнопку "Назад"
    keyboard = [
        [InlineKeyboardButton("Назад", callback_data='back_to_products')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        message_text,
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# Обработать подтверждение платежа
async def process_payment_confirmation(query, context, payment_code) -> None:
    """Обрабатывает подтверждение платежа пользователем"""
    # Получаем информацию о платеже из базы данных
    payment_info = get_pending_payment_by_code(payment_code)
    
    if not payment_info:
        await query.edit_message_text('Платеж не найден. Пожалуйста, проверьте код платежа.')
        return
    
    # Отправляем уведомление администратору
    admin_id = "ADMIN_ID"  # Замените на реальный ID администратора
    message_text = f"Новый платеж требует подтверждения!\n\n"
    message_text += f"Код платежа: {payment_code}\n"
    message_text += f"Пользователь: {query.from_user.id}\n"
    message_text += f"Товар: {payment_info[3]}\n\n"
    message_text += f"Для подтверждения используйте команду: /confirm {payment_code}"
    
    # Здесь нужно отправить сообщение администратору
    # await context.bot.send_message(chat_id=admin_id, text=message_text)
    
    # Отправляем сообщение пользователю
    await query.edit_message_text("Ваш платеж отправлен на подтверждение администратору. Пожалуйста, ожидайте.")

# Команда для подтверждения платежа администратором
async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Подтверждение платежа администратором"""
    # Проверяем, что команду отправил администратор
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("У вас нет прав для выполнения этой команды.")
        return
    
    # Проверяем, что передан код платежа
    if len(context.args) != 1:
        await update.message.reply_text("Использование: /confirm <код_платежа>")
        return
    
    payment_code = context.args[0]
    
    # Получаем информацию о платеже из базы данных
    payment_info = get_pending_payment_by_code(payment_code)
    
    if not payment_info:
        await update.message.reply_text('Платеж не найден. Пожалуйста, проверьте код платежа.')
        return
    
    # Подтверждаем платеж
    if database.confirm_payment(payment_info[0]):
        # Отправляем сообщение пользователю с ссылкой на товар
        user_id = payment_info[1]
        product_id = payment_info[2]
        product = PRODUCTS.get(product_id)
        
        if product and "download_link" in product:
            download_link = product["download_link"]
            message_text = f"Ваш платеж успешно подтвержден!\n\n"
            message_text += f"Ссылка на скачивание товара: {download_link}"
        else:
            message_text = "Ваш платеж успешно подтвержден! Ссылка на товар будет отправлена отдельно."
        
        # Отправляем сообщение пользователю
        try:
            await context.bot.send_message(chat_id=user_id, text=message_text)
            await update.message.reply_text("Платеж успешно подтвержден. Покупка добавлена в историю пользователя. Сообщение отправлено пользователю.")
        except Exception as e:
            await update.message.reply_text(f"Платеж успешно подтвержден, но не удалось отправить сообщение пользователю: {str(e)}")
    else:
        await update.message.reply_text("Ошибка при подтверждении платежа.")

# Показать историю покупок
async def show_purchase_history(query, context) -> None:
    user_id = query.from_user.id
    purchases = get_user_purchases(user_id)
    
    if not purchases:
        message_text = "На данный момент информация о совершённых вами покупках отсутствует."
    else:
        message_text = "История ваших покупок:\n\n"
        for product_name, purchase_date in purchases:
            message_text += f"• {product_name} - {purchase_date}\n"
    
    keyboard = [
        [InlineKeyboardButton("Назад", callback_data='back_to_main')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        message_text,
        reply_markup=reply_markup
    )

# Вернуться в главное меню из callback
async def start_from_callback(query, context) -> None:
    keyboard = [
        [InlineKeyboardButton("Товары", callback_data='products')],
        [InlineKeyboardButton("История покупок", callback_data='purchase_history')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        'Добро пожаловать в магазин цифровых товаров!',
        reply_markup=reply_markup
    )

def main() -> None:
    """Запуск бота"""
    # Инициализация базы данных
    init_db()
    
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("confirm", confirm_payment))
    application.add_handler(CallbackQueryHandler(button_handler))

    # Запуск бота
    application.run_polling()

if __name__ == '__main__':
    main()