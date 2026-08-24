import asyncio
import logging
import sys
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

# Настройка путей
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
agent_dir = os.path.join(project_root, 'agent')

# Добавляем папку agent в sys.path
if agent_dir not in sys.path:
    sys.path.insert(0, agent_dir)
    logging.info(f"Добавлен путь к agent: {agent_dir}")

# Загружаем .env файл из папки agent
env_path = os.path.join(agent_dir, '.env')
if os.path.exists(env_path):
    load_dotenv(dotenv_path=env_path)
    logging.info(f"✅ .env файл загружен из: {env_path}")
else:
    logging.warning(f"⚠️ .env файл не найден: {env_path}")
    load_dotenv()  # Пытаемся загрузить из корня

# Импортируем классы из agent.py
try:
    from agent import DentalYOLOClassifier, DentalGemmaAgent
    logging.info("✅ Успешно импортированы классы из agent.py")
except ImportError as e:
    logging.error(f"❌ Ошибка импорта из agent.py: {str(e)}")
    logging.error(f"Текущие пути в sys.path: {sys.path}")
    # Проверяем, существует ли файл agent.py
    agent_file = os.path.join(agent_dir, 'agent.py')
    if os.path.exists(agent_file):
        logging.info(f"✅ Файл agent.py существует: {agent_file}")
    else:
        logging.error(f"❌ Файл agent.py не найден: {agent_file}")
    raise

# Импорт остальных модулей
from app.handlers import router
from app.database import init_db

# Настройка логгера
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("DentalBot")

async def main():
    """Основная функция запуска бота"""
    logger.info("Инициализация базы данных...")
    init_db()
    
    logger.info("Загрузка моделей ИИ...")
    try:
        # Инициализация YOLO классификатора
        yolo_classifier = DentalYOLOClassifier()
        
        # Инициализация Gemma3 агента
        dental_agent = DentalGemmaAgent()
        
        logger.info("✅ Модели ИИ успешно загружены")
    except Exception as e:
        logger.exception(f"❌ Критическая ошибка загрузки моделей: {str(e)}")
        return
    
    logger.info("Инициализация Telegram бота...")
    bot_token = os.getenv("TELEGRAM_TOKEN")
    if not bot_token:
        logger.error("❌ TELEGRAM_TOKEN не найден в .env файле")
        return
    
    bot = Bot(token=bot_token)
    
    # Сохраняем модели в объекте бота для доступа из обработчиков
    bot.yolo_classifier = yolo_classifier
    bot.dental_agent = dental_agent
    
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Подключение роутера
    dp.include_router(router)
    
    logger.info("🚀 Бот запущен и готов к работе!")
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info('🛑 Бот остановлен пользователем')
    except Exception as e:
        logger.exception(f"🔥 Критическая ошибка: {str(e)}")