# Desktop-приложение PyQt6

PyQt6-клиент повторяет функции веб-интерфейса:

- анализ текста;
- анализ изображений;
- Selenium-парсинг сайта через backend;
- история запросов.

## Запуск

Сначала запустите backend из корня проекта:

```bash
python run.py
```

Затем в отдельном терминале:

```bash
cd desktop
pip install -r requirements.txt
python main.py
```

## Сборка `.exe` для Windows

Сборку нужно выполнять на Windows:

```bash
cd desktop
pip install -r requirements.txt
python build.py
```

Готовый файл появится в `desktop/dist/CompetitorMonitor.exe`.

Важно: `.exe` является клиентом. Backend по-прежнему должен быть запущен отдельно на `http://127.0.0.1:8000`.
