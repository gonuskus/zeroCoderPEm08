# Документация

## Структура проекта

```text
.
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── models/
│   │   └── schemas.py
│   └── services/
│       ├── history_service.py
│       ├── openai_service.py
│       └── parser_service.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── desktop/
│   ├── main.py
│   ├── api_client.py
│   ├── styles.py
│   ├── build.py
│   └── requirements.txt
├── requirements.txt
├── run.py
├── env.example.txt
└── history.json
```

## Конфигурация

Проект использует ProxyAPI с OpenAI-совместимым SDK.

```env
PROXY_API_KEY=your_proxy_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
COMPETITOR_URLS=https://www.behance.net,https://dribbble.com,https://www.awwwards.com
```

Base URL по умолчанию: `https://api.proxyapi.ru/openai/v1`.
`COMPETITOR_URLS` задает сайты, которые автоматически обрабатывает `/parsedemo`, если URL не передан вручную.

## API

### `POST /analyze_text` / `POST /analyzetext`

Запрос:

```json
{
  "text": "Текст конкурента для анализа..."
}
```

Ответ:

```json
{
  "success": true,
  "analysis": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "unique_offers": ["..."],
    "recommendations": ["..."],
    "design_score": 8,
    "animation_potential": "...",
    "summary": "..."
  },
  "error": null
}
```

### `POST /analyze_image` / `POST /analyzeimage`

Multipart form-data:

```bash
curl -X POST http://localhost:8000/analyze_image -F "file=@banner.jpg"
```

Ответ содержит описание, маркетинговые инсайты, `visual_style_score`, `design_score`, `animation_potential` и рекомендации.

### `POST /parse_demo` / `GET|POST /parsedemo`

Запрос для ручного URL:

```json
{
  "url": "example.com"
}
```

Backend:

1. добавляет `https://`, если протокол не указан;
2. открывает страницу через Selenium Chrome;
3. извлекает `title`, первый `h1`, первый значимый `p`;
4. делает скриншот;
5. отправляет скриншот и контекст в Vision-модель.
6. сохраняет результат анализа в `history.json`.

Если вызвать `/parsedemo` без тела запроса, backend обработает все URL из `COMPETITOR_URLS` в `config.py`/`.env` и вернет их в поле `items`.

### `GET /history`

Возвращает последние 10 запросов.

### `DELETE /history`

Очищает `history.json`.

## Мультимодальность

Текстовые сценарии анализируют позиционирование, УТП, сильные и слабые стороны конкурента.

Изображения и сайты анализируются через vision-модель: баннеры, скриншоты сайтов, упаковка, визуальный стиль, CTA и UX/UI.

## Логирование

Логи выводятся в консоль и включают:

- входящие HTTP-запросы;
- длительность endpoint-обработки;
- этапы Selenium-парсинга;
- параметры AI-запросов без раскрытия ключа;
- ошибки ProxyAPI, Selenium и истории.
