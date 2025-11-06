"""
Упрощенный модуль для работы с конфигурацией бота.
Data-driven подход: все элементы генерируются из YAML структуры.
"""

import yaml
import json
import logging
from pathlib import Path
from typing import Dict, Optional, Any, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class FAQItem:
    """Элемент FAQ"""
    title: str
    text: str
    button_text: str


class ConfigManager:
    """Упрощенный менеджер конфигурации бота"""
    
    def __init__(self, config_path: str = "config.yaml", groups_path: str = "forward_groups.json"):
        self.config_path = Path(config_path)
        self.groups_path = Path(groups_path)
        self._config: Dict[str, Any] = {}
        self._groups_config: Dict[str, Any] = {}
        self.load_config()
        self.load_groups_config()
    
    def load_config(self) -> None:
        """Загружает конфигурацию из YAML файла"""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Конфигурационный файл не найден: {self.config_path}")
            
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self._config = yaml.safe_load(file) or {}
                logger.info(f"Конфигурация загружена из {self.config_path}")
                
        except FileNotFoundError:
            logger.error(f"Файл конфигурации не найден: {self.config_path}")
            self._config = {}
        except yaml.YAMLError as e:
            logger.error(f"Ошибка при парсинге YAML: {e}")
            self._config = {}
        except Exception as e:
            logger.error(f"Ошибка при загрузке конфигурации: {e}")
            self._config = {}
    
    def get_bot_name(self) -> str:
        """Возвращает название бота"""
        return self._config.get('bot', {}).get('name', 'FAQ Бот')
    
    def get_message(self, key: str, **kwargs) -> str:
        """Возвращает сообщение по ключу с поддержкой форматирования"""
        messages = self._config.get('bot', {}).get('messages', {})
        message = messages.get(key, f"Сообщение '{key}' не найдено")
        
        if kwargs:
            try:
                return message.format(**kwargs)
            except KeyError as e:
                logger.warning(f"Ошибка форматирования сообщения '{key}': {e}")
                return message
        
        return message
    
    def get_admin_message(self, key: str, **kwargs) -> str:
        """Возвращает админское сообщение по ключу"""
        admin_messages = self._config.get('admin', {}).get('messages', {})
        message = admin_messages.get(key, f"Админское сообщение '{key}' не найдено")
        
        if kwargs:
            try:
                return message.format(**kwargs)
            except KeyError as e:
                logger.warning(f"Ошибка форматирования админского сообщения '{key}': {e}")
                return message
        
        return message
    
    def get_faq_items(self) -> Dict[str, FAQItem]:
        """Возвращает все FAQ элементы"""
        faq_data = self._config.get('faq', {})
        items = {}
        
        for key, item_data in faq_data.items():
            items[key] = FAQItem(
                title=item_data.get('title', ''),
                text=item_data.get('text', ''),
                button_text=item_data.get('button_text', item_data.get('title', ''))
            )
        
        return items
    
    def get_faq_item(self, key: str) -> Optional[FAQItem]:
        """Возвращает элемент FAQ по ключу"""
        faq_items = self.get_faq_items()
        return faq_items.get(key)
    
    def get_special_buttons(self) -> Dict[str, Any]:
        """Возвращает специальные кнопки (не FAQ)"""
        return self._config.get('special', {})
    
    def get_navigation_text(self, key: str) -> str:
        """Возвращает текст навигационных кнопок"""
        navigation = self._config.get('navigation', {})
        return navigation.get(key, f"Кнопка '{key}' не найдена")
    
    def reload_config(self) -> None:
        """Перезагружает конфигурацию"""
        logger.info("Перезагрузка конфигурации...")
        self.load_config()
    
    def load_groups_config(self) -> None:
        """Загружает конфигурацию групп для пересылки из JSON файла"""
        try:
            if not self.groups_path.exists():
                # Создаем файл с пустой конфигурацией
                self._groups_config = {"forward_groups": []}
                self.save_groups_config()
                logger.info(f"Создан новый файл конфигурации групп: {self.groups_path}")
                return
            
            with open(self.groups_path, 'r', encoding='utf-8') as file:
                self._groups_config = json.load(file)
                logger.info(f"Конфигурация групп загружена из {self.groups_path}")
                
        except json.JSONDecodeError as e:
            logger.error(f"Ошибка при парсинге JSON: {e}")
            self._groups_config = {"forward_groups": []}
        except Exception as e:
            logger.error(f"Ошибка при загрузке конфигурации групп: {e}")
            self._groups_config = {"forward_groups": []}
    
    def save_groups_config(self) -> bool:
        """Сохраняет конфигурацию групп в JSON файл"""
        try:
            with open(self.groups_path, 'w', encoding='utf-8') as file:
                json.dump(self._groups_config, file, indent=2, ensure_ascii=False)
            logger.info(f"Конфигурация групп сохранена в {self.groups_path}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при сохранении конфигурации групп: {e}")
            return False
    
    def get_forward_groups(self) -> List[int]:
        """Возвращает список ID групп для пересылки сообщений"""
        return self._groups_config.get('forward_groups', [])
    
    def add_forward_group(self, group_id: int) -> bool:
        """Добавляет группу для пересылки сообщений"""
        groups = self._groups_config.get('forward_groups', [])
        if group_id not in groups:
            groups.append(group_id)
            self._groups_config['forward_groups'] = groups
            return self.save_groups_config()
        return False
    
    def remove_forward_group(self, group_id: int) -> bool:
        """Удаляет группу из списка пересылки"""
        groups = self._groups_config.get('forward_groups', [])
        if group_id in groups:
            groups.remove(group_id)
            self._groups_config['forward_groups'] = groups
            return self.save_groups_config()
        return False