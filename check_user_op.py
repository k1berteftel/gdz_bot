import asyncio
from database.build import PostgresBuild
from database.action_data_class import DataInteraction
from config_data.config import load_config

async def check_user_op_status():
    config = load_config()
    db = PostgresBuild(config.db.dns)
    sessions = db.session()
    session = DataInteraction(sessions)
    
    user_id = 1057871387
    
    # Получаем пользователя
    user = await session.get_user(user_id)
    
    # Получаем настройки ОП
    op_settings = await session.get_op_settings()
    
    print("=" * 60)
    print("ИНФОРМАЦИЯ О ПОЛЬЗОВАТЕЛЕ:")
    print("=" * 60)
    print(f"User ID: {user.user_id}")
    print(f"Имя: {user.name} (@{user.username})")
    print(f"Баланс: {user.balance}")
    print(f"ОП пройдена: {user.op}")
    print(f"Последнее прохождение ОП: {user.last_op}")
    print(f"Есть подписка: {user.sub is not None}")
    print(f"Premium: {user.premium}")
    print()
    print("=" * 60)
    print("НАСТРОЙКИ ОП:")
    print("=" * 60)
    print(f"Режим: {op_settings.mode}")
    print(f"Период (часов): {op_settings.period}")
    print(f"Flyer слоты: {op_settings.flyer_slots}")
    print(f"Subgram слоты: {op_settings.subgram_slots}")
    print()
    
    # Анализ проблемы
    print("=" * 60)
    print("АНАЛИЗ ПРОБЛЕМЫ:")
    print("=" * 60)
    
    if user.sub:
        print("✅ У пользователя есть подписка - ОП не требуется")
    elif user.last_op:
        from datetime import datetime, timedelta
        time_since_op = datetime.now() - user.last_op
        hours_since_op = time_since_op.total_seconds() / 3600
        print(f"⏱️  С последнего прохождения ОП прошло: {hours_since_op:.2f} часов")
        print(f"⚙️  Период повторного прохождения: {op_settings.period} часов")
        
        if hours_since_op < op_settings.period:
            print(f"✅ ОП не требуется (осталось {op_settings.period - hours_since_op:.2f} часов)")
        else:
            print(f"❌ Пора снова проходить ОП (прошло на {hours_since_op - op_settings.period:.2f} часов больше)")
    else:
        print("❌ Пользователь никогда не проходил ОП (last_op = None)")
        print("   Необходимо пройти ОП в первый раз!")

if __name__ == '__main__':
    asyncio.run(check_user_op_status())
