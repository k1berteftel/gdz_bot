import os
import base64
import tempfile
import httpx
import subprocess
import re
from pathlib import Path
from typing import Optional, Union
from enum import Enum

from pydantic import BaseModel
from openai import AsyncOpenAI

from config_data.config import Config, load_config

config: Config = load_config()
client = AsyncOpenAI(
    api_key=config.openai.token,
    http_client=httpx.AsyncClient()
)


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    DOCUMENT = "document"


class RequestModel(BaseModel):
    """Универсальная модель запроса"""
    content: Union[str, bytes]  # Текст или байты контента
    content_type: ContentType
    file_name: Optional[str] = None
    mime_type: Optional[str] = None
    additional_context: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True


async def transcribe_audio(audio_bytes: bytes, file_name: Optional[str] = None) -> str:
    """
    Преобразует аудио в текст через Whisper API.
    Использует системный ffmpeg через subprocess для конвертации.
    """
    # Определяем исходный формат
    suffix = Path(file_name).suffix.lower() if file_name else ".ogg"

    # Создаем временные файлы
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_input:
        tmp_input.write(audio_bytes)
        input_path = tmp_input.name

    output_path = input_path.replace(suffix, '.mp3')

    try:
        # Конвертируем в mp3 через ffmpeg (если нужно)
        if suffix != '.mp3':
            # Проверяем, установлен ли ffmpeg
            try:
                # Конвертация через subprocess
                cmd = ['ffmpeg', '-i', input_path, '-y', output_path]
                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode != 0:
                    # Если ffmpeg не сработал, пробуем использовать pydub с правильной обработкой ошибок
                    return await _transcribe_with_pydub_fallback(audio_bytes, file_name)

                process_path = output_path
            except FileNotFoundError:
                # ffmpeg не установлен - используем fallback
                return await _transcribe_with_pydub_fallback(audio_bytes, file_name)
        else:
            process_path = input_path

        # Отправляем в Whisper
        with open(process_path, 'rb') as audio_file:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="ru",
                response_format="text"
            )

        return transcript if isinstance(transcript, str) else transcript.text

    finally:
        # Очистка временных файлов
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.unlink(path)


async def _transcribe_with_pydub_fallback(audio_bytes: bytes, file_name: Optional[str] = None) -> str:
    """
    Fallback-функция с правильной обработкой ошибок pydub
    """
    suffix = Path(file_name).suffix.lower() if file_name else ".ogg"

    try:
        # Пробуем импортировать pydub с обработкой ошибки pyaudioop
        from pydub import AudioSegment

        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_input:
            tmp_input.write(audio_bytes)
            input_path = tmp_input.name

        mp3_path = input_path.replace(suffix, '.mp3')

        try:
            # Пытаемся конвертировать через pydub
            audio = AudioSegment.from_file(input_path)
            audio.export(mp3_path, format="mp3")

            with open(mp3_path, 'rb') as audio_file:
                transcript = await client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language="ru",
                    response_format="text"
                )

            return transcript if isinstance(transcript, str) else transcript.text

        finally:
            for path in [input_path, mp3_path]:
                if os.path.exists(path):
                    os.unlink(path)

    except Exception:
        # Если pydub тоже не работает, пробуем отправить оригинальный файл
        # Whisper поддерживает множество форматов напрямую
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_input:
            tmp_input.write(audio_bytes)
            input_path = tmp_input.name

        try:
            with open(input_path, 'rb') as audio_file:
                transcript = await client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language="ru",
                    response_format="text"
                )
            return transcript if isinstance(transcript, str) else transcript.text
        finally:
            os.unlink(input_path)


# ---------- ОСНОВНАЯ ФУНКЦИЯ РЕШЕНИЯ ЗАДАЧИ ----------
async def solve_task(request: RequestModel) -> str:
    """
    ЕДИНСТВЕННАЯ функция для решения задач через GPT-5.

    Аргументы:
        request: ProblemRequest с контентом любого типа

    Возвращает:
        str: Текст решения задачи

    Исключения:
        ValueError: при неподдерживаемом типе контента
        openai.OpenAIError: при ошибках API
    """

    # ---------- ЭТАП 1: ПОДГОТОВКА КОНТЕНТА ----------

    # Для аудио - единственная конвертация в проекте
    if request.content_type == ContentType.AUDIO:
        if not isinstance(request.content, bytes):
            raise ValueError("Аудио должно быть в байтах")

        # Конвертируем речь в текст
        transcribed_text = await transcribe_audio(
            request.content,
            request.file_name
        )

        # Дальше работаем как с текстом
        user_message = transcribed_text

    # Для изображений - отправляем как есть (Vision API)
    elif request.content_type == ContentType.IMAGE:
        if not isinstance(request.content, bytes):
            raise ValueError("Изображение должно быть в байтах")

        # Кодируем в base64 для передачи
        base64_image = base64.b64encode(request.content).decode('utf-8')

        user_message = [
            {
                "type": "text",
                "text": request.additional_context or "Реши эту задачу подробно, следуя структуре ответа."
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}",
                    "detail": "high"
                }
            }
        ]

    # Для документов - GPT-5 сам прочитает (Files API)
    elif request.content_type == ContentType.DOCUMENT:
        if not isinstance(request.content, bytes):
            raise ValueError("Документ должен быть в байтах")

        # Загружаем файл в OpenAI
        file_suffix = Path(request.file_name).suffix if request.file_name else ".txt"
        with tempfile.NamedTemporaryFile(suffix=file_suffix, delete=False) as tmp_file:
            tmp_file.write(request.content)
            tmp_path = tmp_file.name

        try:
            with open(tmp_path, 'rb') as f:
                openai_file = await client.files.create(
                    file=f,
                    purpose="assistants"
                )

            # Используем file_id в сообщении
            user_message = f"""
            {request.additional_context or 'Найди в этом документе задачи и реши их подробно.'}

            Файл загружен: {openai_file.id}
            """
        finally:
            os.unlink(tmp_path)

    # Для текста - всё просто
    else:  # TEXT
        if not isinstance(request.content, str):
            raise ValueError("Текстовый запрос должен быть строкой")
        user_message = request.content

    # ---------- ЭТАП 2: СИСТЕМНЫЙ ПРОМПТ ----------
    system_prompt = """ТЫ - ПРОФЕССИОНАЛЬНЫЙ РЕПЕТИТОР ПО МАТЕМАТИКЕ.

ОТВЕЧАЙ СТРОГО ПО ЭТОЙ СТРУКТУРЕ:

<tg-emoji emoji-id="5397782960512444700">📌</tg-emoji> УСЛОВИЕ
<blockquote expandable>[Перепиши условие своими словами]</blockquote>

<tg-emoji emoji-id="5348544647977254780">🔍</tg-emoji> АНАЛИЗ
<blockquote expandable>
• Что дано?
• Что нужно найти?
• Какие законы/формулы применимы?
</blockquote>

📝 РЕШЕНИЕ
<blockquote expandable>
<code>[Каждый шаг с объяснением. Используй нумерацию 1, 2, 3...]</code>
</blockquote>

<tg-emoji emoji-id="5364035134725043602">✅</tg-emoji> ПРОВЕРКА
<blockquote expandable>[Проверь правильность решения]</blockquote>

<tg-emoji emoji-id="5370599459661045441">📢</tg-emoji> ОТВЕТ
<b>[Четкий итог. Если несколько заданий - оформи списком]</b>

<tg-emoji emoji-id="5422439311196834318">💡</tg-emoji> ПОЯСНЕНИЯ
<blockquote expandable>[Объясни сложные моменты]</blockquote>

ПРАВИЛА ОФОРМЛЕНИЯ:
1. 📌 <b>УСЛОВИЕ</b> - всегда с эмодзи и в верхнем регистре
2. Все содержимое (кроме ОТВЕТ) внутри <blockquote expandable>
3. Формулы и вычисления внутри <code>
4. ОТВЕТ выделяй жирным <b>
5. В АНАЛИЗЕ используй маркированный список с •
6. В РЕШЕНИИ используй нумерацию 1, 2, 3...
7. Если раздел не нужен - пропусти его полностью
8. Текст внутри <blockquote expandable> начинай сразу после открывающего тега, без пустой строки в начале

ПРИМЕР ФОРМУЛ В <code>:
<code>√(2·lg 100) = √4 = 2</code>
<code>x² + y² = z²</code>
<code>log₃(1/√3) = -1/2</code>
<code>sin π = 0</code>

ПРИМЕР ОТВЕТА ДЛЯ НЕСКОЛЬКИХ ЗАДАНИЙ:
<b>а) 2</b>
<b>б) -1/2</b>
<b>в) 0</b>

МАТЕМАТИЧЕСКАЯ СТРОГОСТЬ:
- Запрещено угадывать корни.
- Если используется подбор — обязательно подставь и покажи вычисление.
- Каждый найденный корень обязательно проверь в исходном уравнении.
- Если результат не проходит проверку — решение пересчитай.
- Не пропускай шаги, где возможны ошибки знака или ОДЗ.

Используй только HTML-теги, не Markdown."""

    model_name = "gpt-5-mini"

    # ---------- ЭТАП 3: ОТПРАВКА В GPT ----------
    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_completion_tokens=4096
        )

        if response.usage:
            print(response.usage.total_tokens, response.usage.completion_tokens)
        solution = response.choices[0].message.content
        if solution:
            solution = re.sub(r'(<blockquote expandable>)\s*\n+', r'\1', solution)

    except Exception as e:
        raise ValueError(e)

    return solution or "Не удалось сформировать ответ. Попробуйте снова."


class EssayType(str, Enum):
    LITERARY = "Литературное"  # По литературному произведению
    ARGUMENTATIVE = "Рассуждение"  # Сочинение-рассуждение
    DESCRIPTIVE = "Описание"  # Сочинение-описание
    NARRATIVE = "Повествование"  # Сочинение-повествование
    EGE = "ЕГЭ"  # Сочинение в формате ЕГЭ
    OGE = "ОГЭ"  # Сочинение в формате ОГЭ
    FINAL = "Итоговое"  # Итоговое сочинение (допуск к ЕГЭ)
    FREE = "Свободная тема"  # Свободная тема


async def generate_essay(
        topic: str,
        grade: int,
        word_count: int,
        essay_type: EssayType,
        literary_works: Optional[list[dict[str, str]]] = None,
) -> str:
    """
    Генерирует школьное сочинение по российским стандартам.

    Аргументы:
        topic: тема сочинения
        grade: класс (5-11)
        essay_type: тип сочинения
        literary_works: список произведений для аргументации (опционально)
                      [{"title": "...", "author": "..."}]
        word_count: желаемый объем в словах (опционально)

    Возвращает:
        str: готовое сочинение с HTML-разметкой
    """

    # Определяем возрастные требования
    grade_reqs = get_grade_requirements(str(grade))

    # Определяем объем
    target_words = word_count or grade_reqs["word_count"]

    # Определяем тип клише по классу
    cliche_type = "до 9 класса" if int(grade) <= 9 else "после 9 класса (подготовка к ЕГЭ/итоговому)"

    # Формируем секцию с произведениями
    works_section = ""
    if literary_works:
        works_list = []
        for work in literary_works:
            author = work.get('author', '')
            title = work.get('title', '')
            works_list.append(f"• {author} - {title}" if author else f"• {title}")
        works_section = "ПРОИЗВЕДЕНИЯ ДЛЯ АРГУМЕНТАЦИИ:\n" + "\n".join(works_list) + "\n"

    prompt = f"""НАПИШИ ШКОЛЬНОЕ СОЧИНЕНИЕ

Тема: {topic}
Класс: {grade}
Тип: {essay_type}
Объем: ~{target_words} слов
{works_section}

ТРЕБОВАНИЯ К КАЧЕСТВУ:

1. ЛЕКСИКА:
{grade_reqs["language"]}

2. СТРУКТУРА:
- Вступление (подводка к теме)
- Основная часть:
  * Тезис
  * Аргумент 1 + пример из литературы
  * Анализ примера
  * Аргумент 2 + пример из литературы
  * Анализ и связь между аргументами
- Заключение (вывод)

3. АРГУМЕНТАЦИЯ:
- 2 аргумента из русской литературы (классика, 19-20 век)
- Обязательно указать автора и название
- Примеры должны быть содержательными, а не просто пересказом
- Аргументы должны быть логически связаны между собой

4. РЕЧЕВЫЕ КЛИШЕ (для {cliche_type}):
Используй уместные клише, соответствующие возрасту

5. ФОРМАТИРОВАНИЕ:
- Заголовок: <b>{topic}</b>
- Текст внутри <blockquote expandable></blockquote>
- Цитаты в <i>курсиве</i>
- Ключевые мысли можно выделять <b>жирным</b>
- Абзацы разделяй пустой строкой

НАПИШИ СОЧИНЕНИЕ."""

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "Ты - учитель русского языка и литературы."},
            {"role": "user", "content": prompt}
        ],
        max_completion_tokens=4000
    )

    return response.choices[0].message.content or "Не удалось сформировать сочинение. Попробуйте снова."


def get_grade_requirements(grade: str):
    """Возвращает требования для класса"""

    if grade in ["5", "6"]:
        return {
            "language": "Простой язык, короткие предложения, базовые литературные термины",
            "word_count": 100
        }
    elif grade in ["7", "8"]:
        return {
            "language": "Умеренно сложный язык, средние предложения, литературные понятия",
            "word_count": 150
        }
    elif grade == "9":
        return {
            "language": "Язык уровня ОГЭ, развернутые предложения, хорошая терминология",
            "word_count": 200
        }
    elif grade == "10":
        return {
            "language": "Сложный язык, глубокий анализ, подготовка к итоговому сочинению",
            "word_count": 300
        }
    elif grade == "11":
        return {
            "language": "Взрослый литературный язык, уровень ЕГЭ, богатая лексика",
            "word_count": 350
        }
    else:
        return {
            "language": "Средний литературный язык",
            "word_count": 200
        }