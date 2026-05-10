# Мониторинг конкурентов

Мультимодальный AI-ассистент для анализа сайтов, текстов и визуальных материалов конкурентов. Проект помогает быстро собрать данные с конкурентных сайтов, оценить позиционирование, визуальный стиль, UX-подачу и потенциал анимаций, а затем сохранить результаты в историю для дальнейшего сравнения.

## Основной кейс

Ключевой сценарий проекта — экспресс-аудит конкурентов продуктовых команд.

Пользователь задает список сайтов конкурентов в `COMPETITOR_URLS`, запускает `/parsedemo`, после чего система автоматически:

1. открывает сайты через Selenium Chrome;
2. извлекает `title`, главный заголовок и первый значимый текстовый блок;
3. делает скриншот страницы;
4. отправляет контекст и изображение в AI-модель;
5. возвращает сильные и слабые стороны, УТП, рекомендации, `design_score` и `animation_potential`;
6. сохраняет результат каждого анализа в `history.json`.

Такой сценарий подходит, например, чтобы перед редизайном лендинга быстро понять, как конкуренты строят визуальную и маркетинговую подачу, какие CTA используют, насколько современно выглядит интерфейс и где motion-дизайн может усилить продукт.

## Возможности

- Анализ текста конкурента: сильные/слабые стороны, УТП, рекомендации, краткое резюме.
- Анализ изображений: описание визуала, маркетинговые инсайты, оценка визуального стиля и дизайна.
- Selenium-парсинг сайтов: автоматическое открытие страниц, сбор базового контента и скриншотов.
- AI-анализ сайтов по скриншоту и извлеченному контенту.
- Оценки `design_score` и `visual_style_score` по шкале от 0 до 10.
- Поле `animation_potential` с идеями для микроанимаций, motion-графики и интерактива.
- История последних запросов в `history.json`.
- Веб-интерфейс и отдельное desktop-приложение на PyQt6.

## Стек

- Backend: FastAPI, Pydantic, Uvicorn.
- AI: OpenAI-compatible SDK через ProxyAPI.
- Парсинг: Selenium, Chrome, webdriver-manager.
- Frontend: HTML, CSS, JavaScript.
- Desktop: PyQt6.
- Хранение истории: локальный JSON-файл.

## Промпты для ИИ

Системные промпты вынесены в отдельный модуль `backend/prompts/openai_prompts.py`. Там находятся шаблоны для трех сценариев:

- `TEXT_ANALYSIS_SYSTEM_PROMPT` — анализ текста конкурента.
- `IMAGE_ANALYSIS_SYSTEM_PROMPT` — анализ изображения или визуального макета.
- `WEBSITE_SCREENSHOT_ANALYSIS_SYSTEM_PROMPT` — анализ скриншота сайта после Selenium-парсинга.

Сервис `backend/services/openai_service.py` импортирует эти константы и передает их в `self.client.chat.completions.create(...)` как `system`-сообщения. Если нужно изменить стиль анализа, набор JSON-полей, язык ответа или фокус рекомендаций, редактировать нужно `backend/prompts/openai_prompts.py`.

## Быстрый старт

Создайте и активируйте виртуальное окружение:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

На Windows:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Создайте `.env` на основе `env.example.txt`:

```env
PROXY_API_KEY=your_proxy_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
API_HOST=0.0.0.0
API_PORT=8000
COMPETITOR_URLS=
```

Запустите проект:

```bash
python run.py
```

После запуска доступны:

- Web UI: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Проверка основного сценария

Запустите автоматический анализ конкурентов из `COMPETITOR_URLS`:

```bash
curl http://localhost:8000/parsedemo
```

Ответ содержит массив `items` с результатами по каждому сайту. Успешные результаты автоматически добавляются в историю:

```bash
curl http://localhost:8000/history
```

Для анализа одного сайта можно передать URL вручную:

```bash
curl -X POST http://localhost:8000/parse_demo \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
```

## API

- `POST /analyze_text`, `POST /analyzetext` — анализ конкурентного текста.
- `POST /analyze_image`, `POST /analyzeimage` — анализ изображения или визуального макета.
- `POST /parse_demo` — анализ одного сайта по URL.
- `GET|POST /parsedemo` — автоматический анализ сайтов из `COMPETITOR_URLS`.
- `GET /history` — последние сохраненные запросы.
- `DELETE /history` — очистка истории.
- `GET /health` — проверка состояния backend.

## Desktop

Desktop-клиент находится в папке `desktop/`:

```bash
cd desktop
pip install -r requirements.txt
python main.py
```

Сборка `.exe` выполняется на Windows:

```powershell
cd desktop
python build.py
```

Готовый файл будет создан в `desktop/dist/CompetitorMonitor.exe`.

## Важные замечания

- Для `/parse_demo` и `/parsedemo` должен быть установлен Google Chrome.
- `webdriver-manager` скачивает подходящий ChromeDriver автоматически.
- Значение `PROXY_API_KEY` не должно попадать в публичный репозиторий.
- Файл `history.json` хранит последние результаты локально и может быть очищен через `DELETE /history`.
