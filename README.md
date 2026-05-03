# Telegram Link Opener

Инструмент для автоматического открытия ссылок из Telegram в браузере Chrome через WebSockets.

## Описание
Этот проект состоит из двух частей:
1. **Telegram Бот + WebSocket Сервер**: Принимает сообщения в Telegram, извлекает из них ссылки и транслирует их подключенным клиентам через WebSocket.
2. **Chrome Extension**: Подключается к серверу по WebSocket и автоматически открывает полученные ссылки в новых вкладках браузера.

## Структура проекта
- `bot.py` — Основной скрипт (Telegram бот на aiogram и WebSocket сервер).
- `chrome-ws-extension/` — Исходный код расширения для Chrome.
- `requirements.txt` — Список необходимых Python-библиотек.
- `.env` — Файл настроек (токен бота).
- `bot.db` — SQLite база данных для отслеживания обработанных сообщений.

## Локальная установка

1. **Клонируйте репозиторий:**
   ```bash
   git clone <url_репозитория>
   cd linkopen
   ```

2. **Создайте и активируйте виртуальное окружение:**
   - **Windows:**
     ```bash
     python -m venv venv
     venv\Scripts\activate
     ```
   - **Linux/macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Настройте переменные окружения:**
   Создайте файл `.env` в корневой директории и добавьте ваш токен:
   ```env
   BOT_TOKEN=ваш_токен_от_BotFather
   ```

5. **Запустите бота:**
   ```bash
   python bot.py
   ```

## Установка на Ubuntu Server

1. **Подготовка системы:**
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install python3 python3-venv git -y
   ```

2. **Настройка проекта:**
   Повторите шаги из раздела "Локальная установка" на сервере.

3. **Настройка Systemd сервиса:**
   Создайте файл сервиса (замените `/path/to/linkopen` на реальный путь):
   ```bash
   sudo nano /etc/systemd/system/linkopen.service
   ```
   Пример содержимого:
   ```ini
   [Unit]
   Description=Telegram Link Opener Bot
   After=network.target

   [Service]
   User=root
   WorkingDirectory=/root/projects/linkopen
   ExecStart=/root/projects/linkopen/venv/bin/python bot.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

4. **Управление сервисом:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl start linkopen
   sudo systemctl enable linkopen
   sudo systemctl status linkopen
   ```

## Настройка Chrome Extension

1. Откройте Chrome и перейдите по адресу `chrome://extensions/`.
2. Включите **"Режим разработчика"** (Developer mode) в правом верхнем углу.
3. Нажмите **"Загрузить распакованное расширение"** (Load unpacked) и выберите папку `chrome-ws-extension` из данного проекта.
4. **Настройка IP:**
   - Откройте файл `chrome-ws-extension/background.js`.
   - Найдите строку `const WS_URL = "ws://ТВОЙ_IP:8765";`.
   - Замените `ТВОЙ_IP` на IP-адрес вашего сервера (или `localhost`, если запускаете локально).
   - Обновите расширение в браузере.
