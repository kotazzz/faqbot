"""
Модуль для обработки сообщений пользователей и админских функций.
Пересылает сообщения в группы с дополнительной информацией.
"""

import logging
from typing import Optional
from aiogram import Bot
from aiogram.types import Message

from config_manager import ConfigManager
from keyboard_manager import KeyboardManager

logger = logging.getLogger(__name__)


class MessageHandler:
    """Обработчик сообщений и админских функций"""
    
    def __init__(self, config_manager: ConfigManager, keyboard_manager: KeyboardManager):
        self.config = config_manager
        self.keyboard = keyboard_manager
    
    async def forward_user_message_to_groups(self, bot: Bot, message: Message, admin_id: int) -> bool:
        """
        Пересылает сообщение пользователя:
        - Во все группы, если они добавлены
        - Админу в ЛС, если групп нет
        """
        try:
            user_id = message.from_user.id
            username = message.from_user.username or "Нет username"
            full_name = message.from_user.full_name or "Неизвестно"
            
            groups = self.config.get_forward_groups()
            
            # Если групп нет, пересылаем админу в ЛС
            if not groups:
                logger.info(f"Групп для пересылки не найдено, отправляем админу {admin_id}")
                try:
                    # Пересылаем оригинальное сообщение админу
                    await bot.forward_message(
                        chat_id=admin_id,
                        from_chat_id=message.chat.id,
                        message_id=message.message_id
                    )
                    
                    # Отправляем информацию о пользователе с кнопкой "Ответить"
                    info_text = self.config.get_admin_message(
                        'user_info_template',
                        full_name=full_name,
                        username=username,
                        user_id=user_id
                    )
                    
                    await bot.send_message(
                        admin_id,
                        info_text,
                        reply_markup=self.keyboard.get_reply_keyboard(user_id)
                    )
                    
                    logger.info(f"Сообщение от пользователя {user_id} переслано админу {admin_id}")
                    return True
                    
                except Exception as e:
                    logger.error(f"Ошибка при пересылке админу {admin_id}: {e}")
                    return False
            
            # Пересылаем во все группы
            success = False
            for group_id in groups:
                try:
                    # Пересылаем оригинальное сообщение
                    await bot.forward_message(
                        chat_id=group_id,
                        from_chat_id=message.chat.id,
                        message_id=message.message_id
                    )
                    
                    # Отправляем информацию о пользователе с кнопкой "Ответить"
                    info_text = self.config.get_admin_message(
                        'user_info_template',
                        full_name=full_name,
                        username=username,
                        user_id=user_id
                    )
                    
                    await bot.send_message(
                        group_id,
                        info_text,
                        reply_markup=self.keyboard.get_reply_keyboard(user_id)
                    )
                    
                    logger.info(f"Сообщение от пользователя {user_id} переслано в группу {group_id}")
                    success = True
                    
                except Exception as e:
                    logger.error(f"Ошибка при пересылке в группу {group_id}: {e}")
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка при пересылке сообщения: {e}")
            return False
    
    async def send_admin_reply_to_user(self, bot: Bot, target_user_id: int, 
                                     reply_text: str) -> bool:
        """Отправляет ответ админа пользователю"""
        try:
            user_message_text = self.config.get_admin_message(
                'user_reply_template',
                reply_text=reply_text
            )
            
            await bot.send_message(
                target_user_id,
                user_message_text,
                reply_markup=self.keyboard.get_main_keyboard()
            )
            
            logger.info(f"Админ ответил пользователю {target_user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при отправке ответа пользователю {target_user_id}: {e}")
            return False