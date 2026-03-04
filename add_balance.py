import asyncio
from database.build import PostgresBuild
from database.action_data_class import DataInteraction
from config_data.config import load_config

async def add_balance_to_user():
    # Загружаем конфигурацию
    config = load_config()
    
    # Подключаемся к БД
    db = PostgresBuild(config.db.dns)
    sessions = db.session()
    
    # Создаем экземпляр для работы с данными
    session = DataInteraction(sessions)
    
    user_id = 1057871387
    balance_to_add = 100
    
    # Проверяем, существует ли пользователь
    user_exists = await session.check_user(user_id)
    
    if not user_exists:
        print(f"❌ Пользователь с ID {user_id} не найден в базе данных")
        return
    
    # Получаем текущего пользователя
    user = await session.get_user(user_id)
    old_balance = user.balance
    
    # Добавляем баланс
    await session.increment_user_value(user_id, 'balance', balance_to_add)
    
    # Проверяем результат
    updated_user = await session.get_user(user_id)
    new_balance = updated_user.balance
    
    print(f"✅ Баланс успешно добавлен!")
    print(f"   Пользователь: {updated_user.name} (@{updated_user.username})")
    print(f"   Старый баланс: {old_balance}")
    print(f"   Добавлено: +{balance_to_add}")
    print(f"   Новый баланс: {new_balance}")

if __name__ == '__main__':
    asyncio.run(add_balance_to_user())
