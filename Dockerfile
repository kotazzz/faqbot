# Используем официальный образ Python 3.12
FROM python:3.12-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Копируем файлы зависимостей
COPY pyproject.toml ./

# Устанавливаем uv для управления зависимостями
RUN pip install --no-cache-dir uv

# Устанавливаем зависимости проекта
RUN uv pip install --system aiogram>=3.22.0 python-dotenv>=1.0.0 PyYAML>=6.0.0

# Копируем все файлы проекта
COPY . .

# Создаем пользователя для запуска приложения (безопасность)
RUN useradd -m -u 1000 botuser && \
    chown -R botuser:botuser /app

# Переключаемся на созданного пользователя
USER botuser

# Команда запуска бота
CMD ["python", "main.py"]
