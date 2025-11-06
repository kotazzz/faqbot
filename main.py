"""
Упрощенный FAQ бот.
Версия 2.1 — data-driven подход с автогенерацией клавиатуры из FAQ.

Особенности:
- Автоматическая генерация клавиатуры из FAQ секций
- Упрощенная архитектура без legacy кода
- Простая реализация без усложнений
"""

import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums.parse_mode import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

# Импортируем наши модули
from config_manager import ConfigManager
from keyboard_manager import KeyboardManager
from message_handler import MessageHandler

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Получаем токен бота и ID админа из переменных окружения
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID_STR = os.getenv('ADMIN_ID', '')

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в переменных окружения!")

if not ADMIN_ID_STR:
    raise ValueError("ADMIN_ID не найден в переменных окружения!")

# Парсим ID админа
try:
    ADMIN_ID = int(ADMIN_ID_STR.strip())
    logger.info(f"Админ бота: {ADMIN_ID}")
except ValueError as e:
    raise ValueError(f"Ошибка при парсинге ADMIN_ID: {e}")


# States для FSM
class ContactAdminState(StatesGroup):
    waiting_for_message = State()

class AdminReplyState(StatesGroup):
    waiting_for_reply = State()
    target_user_id = State()


class FAQBot:
    """Упрощенный FAQ бот"""
    
    def __init__(self, token: str, admin_id: int):
        self.token = token
        self.admin_id = admin_id
        
        # Инициализируем менеджеры
        self.config = ConfigManager()
        self.keyboard = KeyboardManager(self.config)
        self.message_handler = MessageHandler(self.config, self.keyboard)
        
        # Инициализируем бот и диспетчер
        default_props = DefaultBotProperties(parse_mode=ParseMode.HTML)
        self.bot = Bot(token=self.token, default=default_props)
        self.dp = Dispatcher(storage=MemoryStorage())

        # Регистрируем обработчики
        self._register_handlers()

        logger.info(f"Бот {self.config.get_bot_name()} готов к работе")
    
    def _register_handlers(self):
        """Регистрирует обработчики"""
        # Команды
        self.dp.message(Command("start"))(self.cmd_start)
        self.dp.message(Command("help"))(self.cmd_help)
        self.dp.message(Command("menu"))(self.cmd_menu)
        self.dp.message(Command("whoami"))(self.cmd_whoami)
        self.dp.message(Command("add_group"))(self.cmd_add_group)
        self.dp.message(Command("remove_group"))(self.cmd_remove_group)
        
        # Callback обработчики
        self.dp.callback_query(lambda c: c.data.startswith('faq_'))(self.process_faq_callback)
        self.dp.callback_query(lambda c: c.data == 'back_to_main')(self.process_back_callback)
        self.dp.callback_query(lambda c: c.data == 'contact_admin')(self.process_contact_admin)
        self.dp.callback_query(lambda c: c.data.startswith('reply_'))(self.process_reply_callback)
        
        # Состояния
        self.dp.message(ContactAdminState.waiting_for_message)(self.process_user_message_to_admin)
        self.dp.message(AdminReplyState.waiting_for_reply)(self.process_admin_reply)
        
        # Неизвестные сообщения
        self.dp.message()(self.handle_unknown_message)
    
    async def cmd_start(self, message: types.Message):
        """Обработчик команды /start"""
        welcome_text = self.config.get_message('welcome')
        await message.answer(welcome_text, reply_markup=self.keyboard.get_main_keyboard())
        logger.info(f"Пользователь {message.from_user.id} запустил бота")
    
    async def cmd_help(self, message: types.Message):
        """Обработчик команды /help"""
        help_text = self.config.get_message('help')
        if message.from_user.id == self.admin_id:
            help_text += "\n\n" + self.config.get_message('help_admin')
        await message.answer(help_text)
    
    async def cmd_menu(self, message: types.Message):
        """Обработчик команды /menu"""
        menu_text = self.config.get_message('menu')
        await message.answer(menu_text, reply_markup=self.keyboard.get_main_keyboard())
    
    async def cmd_whoami(self, message: types.Message):
        """Обработчик команды /whoami - показывает информацию о пользователе и чате"""
        user_id = message.from_user.id
        username = message.from_user.username or "Нет username"
        full_name = message.from_user.full_name or "Неизвестно"
        
        # Проверяем, является ли пользователь админом
        is_admin = user_id == self.admin_id
        admin_status = "✅ Да" if is_admin else "❌ Нет"
        
        whoami_text = self.config.get_message(
            'whoami',
            full_name=full_name,
            username=username,
            user_id=user_id,
            admin_status=admin_status
        )
        
        await message.answer(whoami_text)
    
    async def cmd_add_group(self, message: types.Message):
        """Команда для добавления группы для пересылки сообщений"""
        # Проверяем права администратора
        if message.from_user.id != self.admin_id:
            await message.answer(self.config.get_admin_message('permission_denied'))
            return
        
        # Проверяем, что команда используется в группе
        if message.chat.type not in ['group', 'supergroup']:
            await message.answer("❌ Эта команда доступна только в группах!")
            return
        
        group_id = message.chat.id
        
        # Проверяем, не добавлена ли группа уже
        if group_id in self.config.get_forward_groups():
            await message.answer(f"ℹ️ Эта группа уже добавлена для пересылки сообщений.")
            return
        
        # Добавляем группу
        if self.config.add_forward_group(group_id):
            await message.answer(f"✅ Группа успешно добавлена!\n🆔 ID группы: <code>{group_id}</code>")
            logger.info(f"Админ {message.from_user.id} добавил группу {group_id} для пересылки")
        else:
            await message.answer("❌ Ошибка при добавлении группы")
    
    async def cmd_remove_group(self, message: types.Message):
        """Команда для удаления группы из списка пересылки"""
        # Проверяем права администратора
        if message.from_user.id != self.admin_id:
            await message.answer(self.config.get_admin_message('permission_denied'))
            return
        
        # Проверяем, что команда используется в группе
        if message.chat.type not in ['group', 'supergroup']:
            await message.answer("❌ Эта команда доступна только в группах!")
            return
        
        group_id = message.chat.id
        
        # Удаляем группу
        if self.config.remove_forward_group(group_id):
            await message.answer(f"✅ Группа удалена из списка пересылки")
            logger.info(f"Админ {message.from_user.id} удалил группу {group_id} из списка пересылки")
        else:
            await message.answer("❌ Эта группа не была в списке пересылки")
    
    async def cmd_dialogs(self, message: types.Message):
        """Команда для просмотра активных диалогов"""
        if message.from_user.id not in self.admin_ids:
            await message.answer(self.config.get_admin_message('permission_denied'))
            return
        
        dialogs_text = self.message_handler.format_conversations_list()
        await message.answer(dialogs_text)
    
    async def cmd_add_moderator(self, message: types.Message):
        """Команда для добавления модератора"""
        # Проверяем права администратора
        if message.from_user.id not in self.admin_ids:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return
        
        # Парсим команду
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("❌ Использование: /add_moderator <USER_ID>\n\nПример: /add_moderator 123456789")
            return
        
        try:
            user_id = int(parts[1])
        except ValueError:
            await message.answer("❌ Некорректный USER_ID. Должно быть целое число.")
            return
        
        # Проверяем, не является ли пользователь уже модератором
        if user_id in self.config.get_moderators():
            await message.answer(f"ℹ️ Пользователь {user_id} уже является модератором.")
            return
        
        # Добавляем модератора
        if self.config.add_moderator(user_id):
            await message.answer(f"✅ Пользователь {user_id} добавлен в список модераторов.\n\n"
                               f"Модератор может отвечать на запросы пользователей, но не имеет прав на управление конфигом.")
            logger.info(f"Администратор {message.from_user.id} добавил модератора {user_id}")
        else:
            await message.answer("❌ Ошибка при добавлении модератора.")
    
    async def cmd_add_group(self, message: types.Message):
        """Команда для добавления группы для пересылки сообщений"""
        # Проверяем права администратора
        if message.from_user.id != self.admin_id:
            await message.answer(self.config.get_admin_message('permission_denied'))
            return
        
        # Проверяем, что команда используется в группе
        if message.chat.type not in ['group', 'supergroup']:
            await message.answer("❌ Эта команда доступна только в группах!")
            return
        
        group_id = message.chat.id
        
        # Проверяем, не добавлена ли группа уже
        if group_id in self.config.get_forward_groups():
            await message.answer(f"ℹ️ Эта группа уже добавлена для пересылки сообщений.")
            return
        
        # Добавляем группу
        if self.config.add_forward_group(group_id):
            await message.answer(f"✅ Группа успешно добавлена!\n🆔 ID группы: <code>{group_id}</code>")
            logger.info(f"Админ {message.from_user.id} добавил группу {group_id} для пересылки")
        else:
            await message.answer("❌ Ошибка при добавлении группы")
    
    async def process_faq_callback(self, callback_query: types.CallbackQuery):
        """Обработчик нажатий на кнопки FAQ"""
        await callback_query.answer()
        
        faq_key = callback_query.data.replace('faq_', '')
        faq_item = self.config.get_faq_item(faq_key)
        
        if faq_item:
            await callback_query.message.edit_text(
                f"{faq_item.title}\n\n{faq_item.text}",
                reply_markup=self.keyboard.get_back_keyboard()
            )
        else:
            await callback_query.message.edit_text(
                self.config.get_message('section_not_found'),
                reply_markup=self.keyboard.get_back_keyboard()
            )
    
    async def process_back_callback(self, callback_query: types.CallbackQuery, state: FSMContext):
        """Обработчик кнопки 'Назад'"""
        await callback_query.answer()
        await state.clear()
        
        menu_text = self.config.get_message('menu')
        await callback_query.message.edit_text(
            menu_text,
            reply_markup=self.keyboard.get_main_keyboard()
        )
    
    async def process_contact_admin(self, callback_query: types.CallbackQuery, state: FSMContext):
        """Обработчик кнопки 'Связаться с админом'"""
        await callback_query.answer()
        
        contact_prompt = self.config.get_message('contact_admin_prompt')
        await callback_query.message.edit_text(
            contact_prompt,
            reply_markup=self.keyboard.get_contact_keyboard()
        )
        await state.set_state(ContactAdminState.waiting_for_message)
    
    async def process_user_message_to_admin(self, message: types.Message, state: FSMContext):
        """Обработчик сообщения пользователя для админа"""
        # Пересылаем сообщение в группы или админу
        success = await self.message_handler.forward_user_message_to_groups(
            self.bot, message, self.admin_id
        )
        
        if success:
            confirmation_text = self.config.get_message('message_sent_confirmation')
        else:
            confirmation_text = self.config.get_message('message_send_error')
            
        await message.answer(confirmation_text, reply_markup=self.keyboard.get_main_keyboard())
        await state.clear()
    
    async def process_reply_callback(self, callback_query: types.CallbackQuery, state: FSMContext):
        """Обработчик нажатия на кнопку 'Ответить'"""
        await callback_query.answer()
        
        # Извлекаем user_id из callback_data
        user_id = int(callback_query.data.split('_')[1])
        
        # Сохраняем user_id в состояние
        await state.update_data(target_user_id=user_id)
        await state.set_state(AdminReplyState.waiting_for_reply)
        
        await callback_query.message.answer(
            f"✍️ Напишите ваш ответ пользователю (ID: {user_id}):"
        )
    
    async def process_admin_reply(self, message: types.Message, state: FSMContext):
        """Обработчик ответа админа пользователю"""
        data = await state.get_data()
        target_user_id = data.get('target_user_id')
        
        if not target_user_id:
            await message.answer("❌ Ошибка: ID пользователя не найден")
            await state.clear()
            return
        
        success = await self.message_handler.send_admin_reply_to_user(
            self.bot, target_user_id, message.text
        )
        
        if success:
            confirmation = f"✅ Ответ отправлен пользователю {target_user_id}"
        else:
            confirmation = f"❌ Ошибка при отправке ответа пользователю {target_user_id}"
            
        await message.answer(confirmation)
        await state.clear()
    
    async def handle_unknown_message(self, message: types.Message, state: FSMContext):
        """Обработчик неизвестных сообщений"""
        current_state = await state.get_state()
        if current_state:
            return
        
        # В группах не отвечаем на неизвестные сообщения
        if message.chat.type in ['group', 'supergroup']:
            logger.info(f"Игнорируем сообщение в группе {message.chat.id} от пользователя {message.from_user.id}")
            return
        
        # В личных чатах отправляем сообщение "я вас не понимаю"
        unknown_text = self.config.get_message('unknown')
        await message.answer(unknown_text, reply_markup=self.keyboard.get_main_keyboard())
        
        logger.info(f"Пользователь {message.from_user.id} отправил неизвестную команду: {message.text}")
    
    async def start_polling(self):
        """Запускает бота"""
        logger.info(f"Запуск {self.config.get_bot_name()}...")
        await self.dp.start_polling(self.bot)


async def main():
    """Главная функция запуска бота"""
    try:
        bot = FAQBot(BOT_TOKEN, ADMIN_ID)
        await bot.start_polling()
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
    except Exception as e:
        logger.error(f"Ошибка: {e}")


if __name__ == "__main__":
    asyncio.run(main())
