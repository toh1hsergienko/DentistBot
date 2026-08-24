from aiogram import Router, F, types
from aiogram.types import Message, Location
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import asyncio
import logging
import os
from app.keyboards import get_main_keyboard, get_location_keyboard
from app.database import save_photo
from app.utils import get_nearby_dentists

router = Router()
logger = logging.getLogger("Handlers")

# Состояния для FSM
class PhotoState(StatesGroup):
    waiting_for_photo = State()

class QuestionState(StatesGroup):
    waiting_for_question = State()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "👋 Добро пожаловать в DentalHelper Bot!\n\n"
        "Выберите действие:",
        reply_markup=get_main_keyboard()
    )

# Обработка кнопки "Задать вопрос по уходу за зубами"
@router.message(F.text == "❓ Задать вопрос по уходу за зубами")
async def ask_question(message: Message, state: FSMContext):
    await message.answer(
        "💬 Пожалуйста, задайте ваш вопрос по уходу за зубами:",
        reply_markup=None
    )
    await state.set_state(QuestionState.waiting_for_question)

@router.message(QuestionState.waiting_for_question)
async def handle_question(message: Message, state: FSMContext):
    question = message.text
    await message.answer("🧠 Думаю над вашим вопросом... Это может занять до 30 секунд.")
    
    try:
        # Используем asyncio.to_thread для запуска синхронной функции в отдельном потоке
        answer = await asyncio.to_thread(
            message.bot.dental_agent.answer_question, 
            question
        )
        
        clean_answer = answer.replace("✅", "• ").replace("⚠️", "• ")
        clean_answer = clean_answer.replace("•  • ", "• ")
        
        await message.answer(
            clean_answer,  # ← УБРАЛИ parse_mode="HTML"
            reply_markup=get_main_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при генерации ответа: {str(e)}")
        await message.answer(
            "❌ Произошла ошибка при обработке вашего вопроса. Попробуйте позже.",
            reply_markup=get_main_keyboard()
        )
    
    await state.clear()

# Обработка проверки качества зубов
@router.message(F.text == "📸 Проверить качество зубов")
async def check_teeth_quality(message: Message, state: FSMContext):
    await message.answer(
        "📸 Пожалуйста, отправьте четкое фото ваших зубов.\n\n"
        "<i>Важно: фото должно быть хорошо освещено и показывать зубы анфас</i>",
        parse_mode="HTML",
        reply_markup=None
    )
    await state.set_state(PhotoState.waiting_for_photo)

@router.message(PhotoState.waiting_for_photo, F.photo)
async def handle_photo(message: Message, state: FSMContext):
    photo = message.photo[-1]
    file_id = photo.file_id
    
    # Сохранение в БД
    save_photo(message.from_user.id, file_id)
    
    await message.answer("⏳ Скачиваю фото...")
    
    # Получаем временную папку
    temp_dir = os.getenv("TEMP_DIR", "./temp")
    os.makedirs(temp_dir, exist_ok=True)
    
    # Генерируем имя файла
    filename = f"{message.from_user.id}_{message.message_id}.jpg"
    local_path = os.path.join(temp_dir, filename)
    
    try:
        # Скачиваем фото
        file = await message.bot.get_file(file_id)
        await message.bot.download_file(file.file_path, local_path)
        
        await message.answer("🔍 Анализирую ваше фото... Это может занять до 1 минуты.")
        
        # Анализируем изображение через YOLO (синхронная функция в отдельном потоке)
        yolo_result = await asyncio.to_thread(
            message.bot.yolo_classifier.predict,
            local_path
        )
        
        if "error" in yolo_result:
            await message.answer(
                f"❌ Ошибка анализа: {yolo_result['error']}",
                reply_markup=get_main_keyboard()
            )
        else:
            # Генерируем отчет через Gemma3 (синхронная функция в отдельном потоке)
            report = await asyncio.to_thread(
                message.bot.dental_agent.generate_report,
                yolo_result
            )
            
            # Добавим форматирование для лучшей читаемости
            clean_report = report.replace("✅", "• ").replace("⚠️", "• ")
            clean_report = clean_report.replace("•  • ", "• ")  # Убираем дублирование маркеров
            
            await message.answer(
                clean_report,  # ← УБРАЛИ parse_mode="HTML"
                reply_markup=get_main_keyboard()
            )
    
    except Exception as e:
        logger.error(f"Ошибка при анализе фото: {str(e)}")
        await message.answer(
            "❌ Произошла ошибка при анализе фото. Попробуйте позже.",
            reply_markup=get_main_keyboard()
        )
    finally:
        # Удаляем временный файл
        if os.path.exists(local_path):
            os.remove(local_path)
    
    await state.clear()

# Обработка поиска стоматологии
@router.message(F.text == "🏥 Найти стоматологию")
async def find_dentistry(message: Message):
    await message.answer(
        "📍 Для поиска ближайших стоматологий мне нужна ваша геолокация.\n\n"
        "<i>Нажмите кнопку ниже, чтобы отправить местоположение</i>",
        parse_mode="HTML",
        reply_markup=get_location_keyboard()
    )

@router.message(F.location)
async def handle_location(message: Message):
    latitude = message.location.latitude
    longitude = message.location.longitude
    
    await message.answer("🔍 Ищу ближайшие стоматологии...")
    
    try:
        # Используем asyncio.to_thread для запуска синхронной функции в отдельном потоке
        dentists = await asyncio.to_thread(
            get_nearby_dentists,
            latitude,
            longitude,
            7000  # Радиус 7 км
        )
        
        if not dentists:
            await message.answer(
                "😔 Поблизости не найдено стоматологий. Попробуйте:\n"
                "1. Убедиться, что вы используете официальное приложение Telegram\n"
                "2. Проверить настройки геолокации\n"
                "3. Попробовать в другом месте",
                reply_markup=get_main_keyboard()
            )
            return
        
        # Формирование ответа с топ-5 клиник
        response = "🏆 Найдено стоматологий: <b>{}</b>\n\n".format(len(dentists))
        for i, dentist in enumerate(dentists[:5], 1):
            response += (
                f"{i}. <b>{dentist['name']}</b>\n"
                f"📍 {dentist['address']}\n"
                f"📏 {dentist['distance']:.1f} км от вас\n\n"
            )
        
        response += "<i>Данные взяты из OpenStreetMap. Точность может варьироваться.</i>"
        
        await message.answer(
            response,  # ← УБРАЛИ parse_mode="HTML"
            reply_markup=get_main_keyboard()
        )
    
    except Exception as e:
        logger.error(f"Ошибка при поиске стоматологий: {str(e)}")
        await message.answer(
            "❌ Произошла ошибка при поиске стоматологий. Попробуйте позже.",
            reply_markup=get_main_keyboard()
        )