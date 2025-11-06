"""
Упрощенный модуль для управления клавиатурами бота.
Автоматически генерирует клавиатуры на основе FAQ секций из конфигурации.
"""

import logging
from typing import Dict, List
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config_manager import ConfigManager

logger = logging.getLogger(__name__)


class KeyboardManager:
    """Упрощенный менеджер клавиатур - генерирует кнопки из FAQ секций"""
    
    def __init__(self, config_manager: ConfigManager):
        self.config = config_manager
    
    def get_main_keyboard(self) -> InlineKeyboardMarkup:
        """Создает главную клавиатуру автоматически из FAQ секций"""
        try:
            # Получаем все FAQ элементы
            faq_items = self.config.get_faq_items()
            keyboard_rows = []
            current_row = []
            
            # Создаем кнопки для каждого FAQ элемента
            for key, item in faq_items.items():
                button = InlineKeyboardButton(
                    text=item.button_text,
                    callback_data=f"faq_{key}"
                )
                current_row.append(button)
                
                # Добавляем по 2 кнопки в ряд
                if len(current_row) == 2:
                    keyboard_rows.append(current_row)
                    current_row = []
            
            # Добавляем оставшиеся кнопки
            if current_row:
                keyboard_rows.append(current_row)
            
            # Добавляем специальные кнопки (например, "Связаться с админом")
            special_buttons = self.config.get_special_buttons()
            for key, special_data in special_buttons.items():
                if isinstance(special_data, dict):
                    special_button = InlineKeyboardButton(
                        text=special_data.get('text', ''),
                        callback_data=special_data.get('callback', key)
                    )
                    keyboard_rows.append([special_button])
            
            return InlineKeyboardMarkup(inline_keyboard=keyboard_rows)
            
        except Exception as e:
            logger.error(f"Ошибка при создании главной клавиатуры: {e}")
            return self._get_fallback_keyboard()
    
    def get_back_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру с кнопкой 'Назад'"""
        back_text = self.config.get_navigation_text('back')
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=back_text, callback_data="back_to_main")]
        ])
        return keyboard
    
    def get_cancel_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру с кнопкой 'Отмена'"""
        cancel_text = self.config.get_navigation_text('cancel')
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=cancel_text, callback_data="back_to_main")]
        ])
        return keyboard
    
    def get_contact_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру для страницы связи с админом"""
        return self.get_cancel_keyboard()
    
    def get_reply_keyboard(self, user_id: int) -> InlineKeyboardMarkup:
        """Создает клавиатуру с кнопкой 'Ответить' для пересланного сообщения"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Ответить", callback_data=f"reply_{user_id}")]
        ])
        return keyboard
    
    def _get_fallback_keyboard(self) -> InlineKeyboardMarkup:
        """Возвращает резервную клавиатуру на случай ошибок"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="ℹ️ О команде", callback_data="faq_about"),
                InlineKeyboardButton(text="⚙️ Технологии", callback_data="faq_stack")
            ],
            [
                InlineKeyboardButton(text="🚀 Особенности", callback_data="faq_features"),
                InlineKeyboardButton(text="🔒 Безопасность", callback_data="faq_security")
            ],
            [
                InlineKeyboardButton(text="💬 Связаться с админом", callback_data="contact_admin")
            ]
        ])
        return keyboard