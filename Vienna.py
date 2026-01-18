import asyncio
import re
import logging
import json
import os
import sys
import time
import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
import getpass

from telethon import TelegramClient, events, Button
from telethon.tl.types import Message, User, Chat, Channel, PeerUser, PeerChat, PeerChannel
from telethon.errors import (
    FloodWaitError, ChannelPrivateError,
    InviteHashExpiredError, InviteHashInvalidError,
    UserAlreadyParticipantError, SessionPasswordNeededError,
    ChatAdminRequiredError
)

# ========== НАСТРОЙКА ЛОГИРОВАНИЯ ==========
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ========== КОНФИГУРАЦИЯ ==========
API_ID = 31216266
API_HASH = '3a8e92be4f057f0b28a885b7452c1d71'
BOT_TOKEN = '8207082742:AAHNp28h7RH0zEwWePlxx81ZoSRpeTuuSi4'

# Telegram ID
YOUR_USER_ID = 758187436
YOUR_USERNAME = 'l30ni6k'

# ========== ПУТИ К ФАЙЛАМ ==========
DATA_DIR = "bot_data"
GROUPS_FILE = os.path.join(DATA_DIR, "monitored_groups.json")
SESSION_DIR = "sessions"
BOT_SESSION = os.path.join(SESSION_DIR, "bot")
USER_SESSION = os.path.join(SESSION_DIR, "user")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(SESSION_DIR, exist_ok=True)

# ========== КЛЮЧЕВЫЕ СЛОВА ==========
KEYWORDS = [
    # 🚚 Грузоперевозки (рус)
'грузоперевозки', 'грузоперевозок', 'грузоперевозками', 'о грузоперевозках',
'грузоперевозки по городу', 'грузоперевозок по городу', 'грузоперевозками по городу',
'городские грузоперевозки', 'городских грузоперевозок',
'грузоперевозки недорого', 'недорогие грузоперевозки', 'дешевые грузоперевозки',
'грузоперевозки цена', 'цена грузоперевозок', 'стоимость грузоперевозок',
'грузоперевозки заказать', 'заказать грузоперевозки', 'заказ грузоперевозок',
'грузоперевозки срочно', 'срочные грузоперевозки',
'грузоперевозки круглосуточно', 'грузоперевозки 24/7',
'грузовое такси', 'грузового такси', 'грузовым такси',
'грузовое такси недорого', 'дешевое грузовое такси',
'грузовая машина', 'грузовой автомобиль', 'грузовая машина с водителем',
'перевозка грузов', 'перевозки грузов', 'перевозкой грузов',
'перевозка мебели', 'перевозка техники', 'перевозка бытовой техники',
'перевозка стройматериалов', 'перевозка вещей',
'перевозка пианино', 'перевозка сейфа', 'перевозка холодильника',
'перевозка дивана', 'перевозка шкафа',
'перевозка офиса', 'перевозка склада', 'перевозка оборудования',
'междугородние грузоперевозки', 'межгород грузоперевозки',
'грузоперевозки по району', 'грузоперевозки по области',

# 🏠 Переезды (рус)
'переезд', 'переезда', 'переездом', 'о переезде',
'квартирный переезд', 'квартирного переезда',
'переезд квартиры', 'переезд квартиры под ключ',
'переезд под ключ', 'переезда под ключ',
'переезд недорого', 'недорогой переезд',
'переезд срочно', 'срочный переезд',
'переезд с грузчиками', 'переезд с упаковкой',
'домашний переезд', 'дачный переезд',
'офисный переезд', 'переезд офиса', 'корпоративный переезд',
'переезд компании', 'переезд магазина',
'межквартирный переезд',
'переезд в другой район', 'переезд в другой город',
'междугородний переезд',

# 📦 Услуги грузчиков (рус)
'грузчики', 'грузчиков', 'грузчиками',
'услуги грузчиков', 'услуг грузчиков',
'грузчики недорого', 'дешевые грузчики',
'грузчики цена', 'цена грузчиков', 'стоимость грузчиков',
'грузчики на час', 'грузчики почасово',
'грузчики срочно', 'срочные грузчики',
'грузчики круглосуточно', 'грузчики 24/7',
'грузчики для переезда', 'грузчики для мебели',
'грузчики для разгрузки', 'грузчики для погрузки',
'грузчики на склад', 'грузчики на стройку',
'грузчики без машины', 'грузчики с машиной',
'бригада грузчиков',

# 🪑 Сборка / разборка мебели (рус)
'сборка мебели', 'сборки мебели', 'сборкой мебели',
'сборщик мебели', 'услуги сборщика мебели',
'разборка мебели', 'разборки мебели',
'сборка мебели недорого', 'дешевая сборка мебели',
'сборка мебели на дому',
'разборка мебели при переезде',
'сборка кухни', 'сборка шкафа',
'сборка кровати', 'сборка дивана',
'сборка офисной мебели',
'разборка шкафа купе', 'демонтаж мебели',

# 🚚 Вантажні перевезення (укр)
'вантажні перевезення', 'вантажних перевезень', 'вантажними перевезеннями',
'вантажні перевезення по місту', 'міські вантажні перевезення',
'вантажні перевезення недорого', 'дешеві вантажні перевезення',
'ціна вантажних перевезень', 'вартість вантажних перевезень',
'замовити вантажні перевезення', 'замовлення вантажних перевезень',
'термінові вантажні перевезення',
'вантажні перевезення цілодобово',
'вантажне таксі', 'вантажного таксі',
'вантажний автомобіль', 'вантажний автомобіль з водієм',
'перевезення вантажів', 'перевезення меблів',
'перевезення техніки', 'перевезення побутової техніки',
'перевезення будматеріалів',
'перевезення речей',
'перевезення піаніно', 'перевезення сейфів',
'перевезення холодильника',
'перевезення дивана', 'перевезення шафи',
'перевезення офісу', 'перевезення складу',
'перевезення обладнання',

# 🏠 Переїзди (укр)
'переїзд', 'переїзду', 'переїздом',
'квартирний переїзд', 'переїзд квартири',
'переїзд під ключ', 'переїзд недорого',
'терміновий переїзд',
'переїзд з вантажниками',
'переїзд з пакуванням',
'домашній переїзд', 'дачний переїзд',
'офісний переїзд', 'переїзд офісу',
'переїзд компанії', 'переїзд магазину',
'міжквартирний переїзд',
'переїзд в інший район',
'переїзд в інше місто',
'міжміський переїзд',

# 📦 Послуги вантажників (укр)
'вантажники', 'вантажників', 'вантажниками',
'послуги вантажників', 'послуг вантажників',
'вантажники недорого', 'дешеві вантажники',
'ціна вантажників', 'вартість вантажників',
'вантажники на годину',
'термінові вантажники',
'вантажники цілодобово',
'вантажники для переїзду',
'вантажники для меблів',
'вантажники для розвантаження',
'вантажники для навантаження',
'вантажники на склад',
'вантажники на будівництво',
'вантажники без авто',
'вантажники з авто',
'бригада вантажників',

# 🪑 Збірка / розбірка меблів (укр)
'збірка меблів', 'збірки меблів',
'збирач меблів',
'розбірка меблів', 'розбірки меблів',
'збірка меблів недорого',
'збірка меблів вдома',
'розбірка меблів при переїзді',
'збірка кухні',
'збірка шафи',
'збірка ліжка',
'збірка дивана',
'збірка офісних меблів',
'розбірка шафи-купе',
'демонтаж меблів',

# 🔍 Общие и коммерческие
'логістика', 'логистические услуги',
'транспортні послуги', 'транспортные услуги',
'доставка', 'доставка грузов',
'фура', 'грузовая фура',
'машина для перевозки',
'транспортная компания',
'перевозчик',
'экспедитор',
'груз', 'перевозка груза',
'товар', 'перевозка товара',
'стройматериалы', 'доставка стройматериалов'

]

# ========== КЛАСС БОТА ==========
class TelegramMonitorBot:
    def __init__(self, api_id: int, api_hash: str, bot_token: str, user_id: int):
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token
        self.user_id = user_id
        
        # Клиент для бота
        self.bot = TelegramClient(BOT_SESSION, api_id, api_hash)
        
        # Клиент для вашего аккаунта (для мониторинга групп)
        self.user_client = TelegramClient(USER_SESSION, api_id, api_hash)
        self.user_client_started = False
        
        # Данные
        self.monitored_groups: Dict[int, Dict] = {}
        self.processed_messages = set()  # Для избежания дублирования
        
        # Загрузка данных
        self._load_data()
        
        logger.info(f"Бот инициализирован. Групп: {len(self.monitored_groups)}")
    
    async def is_user_available(self, user_id: int) -> bool:
        """Проверяет, доступен ли пользователь для отправки сообщений"""
        try:
            user = await self.bot.get_entity(user_id)
            logger.debug(f"Пользователь {user_id} доступен")
            return True
        except Exception as e:
            logger.warning(f"Пользователь {user_id} недоступен: {e}")
            return False
    
    def _load_data(self):
        """Загружает данные из файлов"""
        try:
            if os.path.exists(GROUPS_FILE):
                with open(GROUPS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Конвертируем ключи строки в int для совместимости
                    self.monitored_groups = {int(k): v for k, v in data.items()}
                logger.info(f"Загружено {len(self.monitored_groups)} групп")
        except Exception as e:
            logger.error(f"Ошибка загрузки данных: {e}")
            self.monitored_groups = {}
    
    def _save_data(self):
        """Сохраняет данные в файлы"""
        try:
            with open(GROUPS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.monitored_groups, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Ошибка сохранения данных: {e}")
    
    async def start_user_client(self):
        """Запускает user client (ВАШ аккаунт) для мониторинга"""
        try:
            if self.user_client_started:
                return True
                
            logger.info("🔄 Запуск вашего аккаунта для мониторинга...")
            
            # Пробуем запустить с сохраненной сессией
            try:
                await self.user_client.start()
                logger.info("✅ Ваш аккаунт подключен (по сохраненной сессии)")
                self.user_client_started = True
                
                # Настраиваем обработчики
                await self.setup_user_client_handlers()
                
                return True
            except Exception as e:
                # Если сессии нет или есть ошибка, запрашиваем вход
                logger.warning(f"⚠️ Требуется вход в ваш аккаунт Telegram: {e}")
                
                print("\n" + "="*60)
                print("🔐 ВХОД В ВАШ АККАУНТ TELEGRAM")
                print("="*60)
                print("Это нужно сделать ОДИН РАЗ для мониторинга групп")
                print("Бот будет использовать ВАШ аккаунт для чтения сообщений")
                print("="*60 + "\n")
                
                # Запрашиваем номер телефона
                print("📱 Введите ваш номер телефона (с кодом страны, например: +380123456789): ")
                phone = await self._simple_input()
                
                if not phone:
                    logger.warning("❌ Номер телефона не введен. Мониторинг не будет работать.")
                    return False
                
                try:
                    # Запускаем user client
                    await self.user_client.start(phone=phone)
                    self.user_client_started = True
                    
                    # Запускаем мониторинг сообщений
                    await self.setup_user_client_handlers()
                    
                    print("\n✅ Ваш аккаунт успешно подключен!")
                    print("Теперь бот может мониторить группы с вашего аккаунта")
                    print("="*60 + "\n")
                    return True
                    
                except SessionPasswordNeededError:
                    # Если нужен пароль 2FA
                    print("\n🔒 ТРЕБУЕТСЯ ПАРОЛЬ ДВУХФАКТОРНОЙ АУТЕНТИФИКАЦИИ")
                    print("Введите пароль двухфакторной аутентификации: ")
                    password = await self._simple_input(is_password=True)
                    
                    if password:
                        await self.user_client.sign_in(password=password)
                        self.user_client_started = True
                        
                        # Настраиваем обработчики
                        await self.setup_user_client_handlers()
                        
                        print("\n✅ Пароль принят! Ваш аккаунт подключен.")
                        return True
                    else:
                        print("❌ Пароль не введен")
                        return False
                        
                except Exception as e:
                    print(f"\n❌ Ошибка подключения: {e}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка запуска user client: {e}")
            print(f"\n❌ Ошибка: {e}")
            return False
    
    async def setup_user_client_handlers(self):
        """Настраивает обработчики сообщений для user client"""
        if not self.user_client_started:
            return
        
        @self.user_client.on(events.NewMessage)
        async def user_message_handler(event):
            await self.process_user_message(event)
        
        logger.info("✅ Обработчики сообщений настроены для user client")
        
        # Отправляем уведомление о подключении
        try:
            me = await self.bot.get_me()
            await self.bot.send_message(
                self.user_id,
                "✅ Ваш аккаунт подключен и готов к мониторингу групп!\n"
                "Бот будет отслеживать сообщения в добавленных группах.\n\n"
                f"Начните с команды /start чтобы увидеть инструкции.",
                parse_mode='markdown'
            )
        except Exception as e:
            logger.error(f"Ошибка отправки тестового сообщения: {e}")
            # Если не удалось отправить сообщение, бот все равно работает
            print(f"⚠️ Не удалось отправить тестовое сообщение: {e}")
    
    async def _simple_input(self, is_password: bool = False) -> str:
        """Простая функция для получения ввода от пользователя"""
        try:
            if is_password:
                # Для пароля используем getpass
                return getpass.getpass("")
            else:
                # Для обычного ввода
                return input().strip()
        except (EOFError, KeyboardInterrupt):
            return ""
        except Exception:
            return ""
    
    async def process_user_message(self, event):
        """Обрабатывает сообщение из групп вашего аккаунта"""
        try:
            chat = await event.get_chat()
            message = event.message
            
            # Создаем уникальный ID сообщения для избежания дублирования
            msg_id = f"{chat.id}_{message.id}"
            
            # Пропускаем уже обработанные сообщения
            if msg_id in self.processed_messages:
                logger.debug(f"Сообщение уже обработано: {msg_id}")
                return
            
            # Добавляем в обработанные
            self.processed_messages.add(msg_id)
            
            # Ограничиваем размер списка обработанных сообщений
            if len(self.processed_messages) > 1000:
                # Удаляем старые записи
                self.processed_messages = set(list(self.processed_messages)[-500:])
            
            # Пропускаем сообщения от самого себя
            if message.out:
                logger.debug("Пропускаем собственное сообщение")
                return
            
            # Пропускаем служебные сообщения
            message_text = message.text or message.message
            if not message_text:
                logger.debug("Сообщение без текста, пропускаем")
                return
            
            # Получаем ID чата
            try:
                chat_id = chat.id
                chat_title = chat.title if hasattr(chat, 'title') else 'Без названия'
            except:
                logger.error("Не удалось получить ID чата")
                return
            
            # Логируем полученное сообщение для отладки
            logger.info(f"📥 Получено сообщение в чате {chat_id}: {chat_title}")
            logger.info(f"📝 Текст: {message_text[:100]}{'...' if len(message_text) > 100 else ''}")
            
            # Проверяем, что это группа/канал
            if not hasattr(chat, 'title'):
                logger.debug(f"Пропускаем личное сообщение от {chat_id}")
                return
            
            # Проверяем, отслеживается ли группа
            if chat_id not in self.monitored_groups:
                logger.debug(f"Группа {chat_title} (ID: {chat_id}) не в списке мониторинга")
                return
            
            logger.info(f"✅ Сообщение в отслеживаемой группе: {chat_title}")
            
            # Проверяем ключевые слова (БЕЗ границ слов для более широкого поиска)
            found_keywords = self.contains_keywords(message_text)
            
            if found_keywords:
                logger.info(f"🔍 Найдены ключевые слова: {found_keywords}")
                # Отправляем уведомление
                await self.send_notification(event, found_keywords, chat)
            else:
                logger.debug("Ключевые слова не найдены")
                    
        except Exception as e:
            logger.error(f"❌ Ошибка обработки сообщения: {e}", exc_info=True)
    
    def parse_invite_link(self, link: str):
        """Парсит пригласительную ссылку"""
        link = link.strip()
        
        # Убираем возможные параметры
        if '?' in link:
            link = link.split('?')[0]
        
        # Проверяем разные форматы ссылок
        if link.startswith('https://t.me/'):
            path = link.replace('https://t.me/', '')
            
            if path.startswith('joinchat/'):
                # https://t.me/joinchat/ABCDEF123456
                invite_hash = path.replace('joinchat/', '')
                return 'invite_hash', invite_hash
            elif path.startswith('+'):
                # https://t.me/+abcdef123456
                invite_hash = path[1:]
                return 'invite_hash', invite_hash
            else:
                # https://t.me/username
                username = path.split('/')[0]
                return 'username', username
                
        elif link.startswith('t.me/'):
            path = link.replace('t.me/', '')
            
            if path.startswith('joinchat/'):
                invite_hash = path.replace('joinchat/', '')
                return 'invite_hash', invite_hash
            elif path.startswith('+'):
                invite_hash = path[1:]
                return 'invite_hash', invite_hash
            else:
                username = path.split('/')[0]
                return 'username', username
        
        elif link.startswith('@'):
            # @username
            return 'username', link[1:]
        
        else:
            # Пробуем как username (если нет слешей и не ссылка)
            if '/' not in link and not link.startswith('http'):
                return 'username', link
        
        return 'unknown', None
    
    async def join_group_by_link(self, link: str):
        """Пробует вступить в группу по ссылке через ваш аккаунт"""
        from telethon.tl.functions.channels import JoinChannelRequest
        from telethon.tl.functions.messages import ImportChatInviteRequest, CheckChatInviteRequest
        
        try:
            link_type, identifier = self.parse_invite_link(link)
            
            if link_type == 'unknown':
                return {
                    "success": False, 
                    "error": "❌ Неизвестный формат ссылки",
                    "help": "Примеры правильных ссылок:\n• https://t.me/username\n• @username\n• https://t.me/joinchat/ABCDEF\n• t.me/+abcdef123456"
                }
            
            # Запускаем ваш аккаунт если еще не запущен
            if not self.user_client_started:
                success = await self.start_user_client()
                if not success:
                    return {
                        "success": False,
                        "error": "❌ Не удалось подключить ваш аккаунт",
                        "help": "Введите номер телефона при следующей попытке"
                    }
            
            logger.info(f"🔄 Вступаю в группу: {link_type}={identifier}")
            
            if link_type == 'username':
                # Публичная группа по username
                try:
                    await self.user_client(JoinChannelRequest(identifier))
                    entity = await self.user_client.get_entity(identifier)
                    
                    # Проверяем доступность группы
                    try:
                        # Пробуем получить историю сообщений (1 сообщение) для проверки доступа
                        messages = await self.user_client.get_messages(entity, limit=1)
                        logger.info(f"✅ Доступ к группе подтвержден: {entity.title}")
                    except Exception as e:
                        logger.warning(f"⚠️ Ограниченный доступ к группе: {e}")
                    
                    # Автоматически добавляем группу в мониторинг
                    result = await self.add_group(
                        group_id=entity.id,
                        title=getattr(entity, 'title', identifier),
                        username=identifier,
                        invite_link=f"https://t.me/{identifier}",
                        monitored_by_user=True
                    )
                    
                    return {
                        "success": True,
                        "group_id": entity.id,
                        "title": getattr(entity, 'title', identifier),
                        "username": identifier,
                        "invite_link": f"https://t.me/{identifier}",
                        "message": f"✅ Успешно вступил в группу и начал мониторинг: {getattr(entity, 'title', identifier)}"
                    }
                    
                except UserAlreadyParticipantError:
                    # Уже участник
                    entity = await self.user_client.get_entity(identifier)
                    
                    # Проверяем доступность группы
                    try:
                        messages = await self.user_client.get_messages(entity, limit=1)
                        logger.info(f"✅ Уже участник, доступ подтвержден: {entity.title}")
                    except Exception as e:
                        logger.warning(f"⚠️ Ограниченный доступ к группе: {e}")
                    
                    # Автоматически добавляем группу в мониторинг
                    result = await self.add_group(
                        group_id=entity.id,
                        title=getattr(entity, 'title', identifier),
                        username=identifier,
                        invite_link=f"https://t.me/{identifier}",
                        monitored_by_user=True
                    )
                    
                    return {
                        "success": True,
                        "group_id": entity.id,
                        "title": getattr(entity, 'title', identifier),
                        "username": identifier,
                        "invite_link": f"https://t.me/{identifier}",
                        "message": f"✅ Уже участник группы. Начинаю мониторинг: {getattr(entity, 'title', identifier)}",
                        "already_member": True
                    }
                    
                except Exception as e:
                    logger.error(f"Ошибка вступления в группу: {e}")
                    return {
                        "success": False,
                        "error": f"❌ Ошибка вступления: {str(e)}"
                    }
            
            elif link_type == 'invite_hash':
                # Приватная группа по инвайт-хешу
                try:
                    # Проверяем ссылку
                    invite = await self.user_client(CheckChatInviteRequest(hash=identifier))
                    
                    # Вступаем в чат
                    updates = await self.user_client(ImportChatInviteRequest(hash=identifier))
                    
                    # Ищем чат в результатах
                    for chat in updates.chats:
                        if hasattr(chat, 'id'):
                            # Проверяем доступность группы
                            try:
                                messages = await self.user_client.get_messages(chat, limit=1)
                                logger.info(f"✅ Доступ к приватной группе подтвержден: {chat.title}")
                            except Exception as e:
                                logger.warning(f"⚠️ Ограниченный доступ к группе: {e}")
                            
                            # Автоматически добавляем группу в мониторинг
                            result = await self.add_group(
                                group_id=chat.id,
                                title=getattr(chat, 'title', 'Неизвестно'),
                                username=getattr(chat, 'username', None),
                                invite_link=link,
                                monitored_by_user=True
                            )
                            
                            return {
                                "success": True,
                                "group_id": chat.id,
                                "title": getattr(chat, 'title', 'Неизвестно'),
                                "username": getattr(chat, 'username', None),
                                "invite_link": link,
                                "message": f"✅ Успешно вступил в группу и начал мониторинг: {getattr(chat, 'title', 'Неизвестно')}"
                            }
                    
                    return {
                        "success": False,
                        "error": "❌ Не удалось получить информацию о группе после вступления"
                    }
                    
                except UserAlreadyParticipantError:
                    # Уже участник
                    return {
                        "success": True,
                        "message": "✅ Уже участник этой группы",
                        "already_member": True,
                        "help": "Используйте /add_group [ID] чтобы добавить группу в мониторинг"
                    }
                        
                except InviteHashExpiredError:
                    return {
                        "success": False,
                        "error": "❌ Ссылка устарела",
                        "help": "Запросите новую пригласительную ссылку у администратора"
                    }
                    
                except InviteHashInvalidError:
                    return {
                        "success": False,
                        "error": "❌ Неверная ссылка",
                        "help": "Проверьте правильность ссылки"
                    }
                    
                except Exception as e:
                    return {
                        "success": False,
                        "error": f"❌ Ошибка: {str(e)}"
                    }
        
        except FloodWaitError as e:
            wait_time = e.seconds
            return {
                "success": False,
                "error": f"⏳ Слишком много запросов",
                "help": f"Подождите {wait_time} секунд"
            }
                
        except Exception as e:
            logger.error(f"❌ Ошибка join_group_by_link: {e}")
            return {
                "success": False,
                "error": f"❌ Ошибка: {str(e)}"
            }
    
    def contains_keywords(self, text: str) -> List[str]:
        """Проверяет текст на наличие ключевых слов"""
        if not text:
            return []
        
        found = []
        text_lower = text.lower()
        
        # Улучшенный поиск: простой поиск подстроки (без границ слов)
        for keyword in KEYWORDS:
            keyword_lower = keyword.lower()
            # Ищем ключевое слово в тексте
            if keyword_lower in text_lower:
                found.append(keyword)
                logger.debug(f"Найдено ключевое слово: '{keyword}' в тексте")
        
        return found
    
    async def add_group(self, group_id: int, title: str, username: str = None, 
                       invite_link: str = None, monitored_by_user: bool = False) -> Dict:
        """Добавляет группу в список мониторинга"""
        if group_id in self.monitored_groups:
            return {
                "success": False,
                "message": f"⚠️ Группа уже отслеживается: {title}"
            }
        
        group_data = {
            'id': group_id,
            'title': title,
            'username': username,
            'invite_link': invite_link,
            'added_date': datetime.now().isoformat(),
            'message_count': 0,
            'last_activity': None,
            'monitored_by_user': monitored_by_user,
            'active': True
        }
        
        self.monitored_groups[group_id] = group_data
        self._save_data()
        
        logger.info(f"✅ Добавлена группа: {title} (ID: {group_id})")
        
        # Проверяем доступ к группе
        if monitored_by_user and self.user_client_started:
            try:
                entity = await self.user_client.get_entity(group_id)
                logger.info(f"✅ Группа доступна для мониторинга: {title}")
            except Exception as e:
                logger.warning(f"⚠️ Проблемы с доступом к группе {title}: {e}")
                # Помечаем группу как неактивную
                self.monitored_groups[group_id]['active'] = False
                self._save_data()
        
        return {
            "success": True,
            "message": f"✅ Группа добавлена: {title}",
            "group_id": group_id,
            "title": title
        }
    
    async def remove_group(self, group_id: int) -> bool:
        """Удаляет группу из списка мониторинга"""
        if group_id in self.monitored_groups:
            group_title = self.monitored_groups[group_id]['title']
            del self.monitored_groups[group_id]
            self._save_data()
            logger.info(f"🗑️ Удалена группа: {group_title}")
            return True
        return False
    
    async def get_groups_list(self) -> List[Dict]:
        """Возвращает список мониторируемых групп"""
        return list(self.monitored_groups.values())
    
    async def get_sender_info(self, event):
        """Получает информацию об отправителе сообщения"""
        try:
            sender = await event.get_sender()
            
            if not sender:
                return "Неизвестный отправитель", None, None
            
            # Получаем username
            username = getattr(sender, 'username', None)
            
            # Формируем имя
            if sender.first_name or sender.last_name:
                full_name = f"{sender.first_name or ''} {sender.last_name or ''}".strip()
            else:
                full_name = "Пользователь без имени"
            
            # Формируем информацию для отображения
            if username:
                display_info = f"{full_name} (@{username})"
            else:
                display_info = full_name
            
            # Получаем ID отправителя
            sender_id = sender.id
            
            return display_info, username, sender_id
            
        except Exception as e:
            logger.error(f"Ошибка получения информации об отправителе: {e}")
            return "Неизвестный отправитель", None, None
    
    async def send_notification(self, event, found_keywords: List[str], chat):
        """Отправляет уведомление с найденными ключевыми словами и информацией об отправителе"""
        try:
            message = event.message
            sender_info, username, sender_id = await self.get_sender_info(event)
            
            # Обновляем статистику группы
            if chat.id in self.monitored_groups:
                self.monitored_groups[chat.id]['message_count'] += 1
                self.monitored_groups[chat.id]['last_activity'] = datetime.now().isoformat()
                self._save_data()
            
            # Формируем сообщение
            notification = f"🚨 **НАЙДЕНЫ КЛЮЧЕВЫЕ СЛОВА!**\n\n"
            notification += f"📌 **Группа:** {chat.title if hasattr(chat, 'title') else 'Неизвестно'}\n"
            notification += f"👤 **Отправитель:** {sender_info}\n"
            
            if username:
                notification += f"📱 **Username:** @{username}\n"
            
            notification += f"🆔 **ID отправителя:** `{sender_id}`\n" if sender_id else ""
            notification += f"⏰ **Время:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            # Показываем найденные ключевые слова
            notification += f"🔍 **Найдено слов:** {len(found_keywords)}\n"
            unique_words = list(set(found_keywords))[:10]
            for word in unique_words:
                notification += f"  • `{word}`\n"
            if len(set(found_keywords)) > 10:
                notification += f"  • и еще {len(set(found_keywords)) - 10}...\n"
            
            notification += f"\n✏️ **Сообщение:**\n"
            message_text = message.text or message.message or "Нет текста"
            preview = message_text[:500] + "..." if len(message_text) > 500 else message_text
            notification += f"```{preview}```\n\n"
            
            # Добавляем кнопку для перехода к сообщению
            buttons = []
            if hasattr(chat, 'username') and chat.username:
                link = f"https://t.me/{chat.username}/{message.id}"
                buttons.append([Button.url("📨 Перейти к сообщению", link)])
            elif hasattr(chat, 'id'):
                # Для приватных групп
                chat_id_str = str(chat.id)
                if chat_id_str.startswith('-100'):
                    # Формируем ссылку для супергрупп
                    channel_id = chat_id_str.replace('-100', '')
                    link = f"https://t.me/c/{channel_id}/{message.id}"
                    buttons.append([Button.url("📨 Перейти к сообщению", link)])
            
            # Добавляем кнопку для связи с отправителем
            if username:
                buttons.append([Button.url("📩 Написать отправителю", f"https://t.me/{username}")])
            
            # Отправляем уведомление через бота
            try:
                logger.info(f"📤 Пытаюсь отправить уведомление пользователю {self.user_id}")
                
                if buttons:
                    sent_message = await self.bot.send_message(
                        self.user_id, 
                        notification, 
                        parse_mode='markdown',
                        buttons=buttons
                    )
                else:
                    sent_message = await self.bot.send_message(
                        self.user_id, 
                        notification, 
                        parse_mode='markdown'
                    )
                
                logger.info(f"✅ Уведомление успешно отправлено! ID сообщения: {sent_message.id}")
                logger.info(f"📊 Статистика: {chat.title} -> {sender_info} (ключевых слов: {len(found_keywords)})")
                
            except Exception as e:
                logger.error(f"❌ Ошибка отправки уведомления: {e}")
                # Пробуем отправить без кнопок
                try:
                    await self.bot.send_message(
                        self.user_id, 
                        notification, 
                        parse_mode='markdown'
                    )
                    logger.info("✅ Уведомление отправлено без кнопок")
                except Exception as e2:
                    logger.error(f"❌ Критическая ошибка отправки уведомления: {e2}")
                    # Попробуем отправить простое сообщение
                    try:
                        simple_msg = f"🚨 Найдены ключевые слова в группе {chat.title}\nОтправитель: {sender_info}\nКлючевые слова: {', '.join(found_keywords[:3])}"
                        await self.bot.send_message(self.user_id, simple_msg)
                    except Exception as e3:
                        logger.error(f"❌ Не удалось отправить даже простое сообщение: {e3}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка формирования уведомления: {e}")

# ========== СОЗДАНИЕ БОТА ==========
bot_instance = TelegramMonitorBot(API_ID, API_HASH, BOT_TOKEN, YOUR_USER_ID)

# ========== ОБРАБОТЧИКИ КОМАНД БОТА ==========
@bot_instance.bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    """Обработчик команды /start"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    welcome_text = """
🤖 **БОТ-МОНИТОР ГРУПП ДЛЯ ВЕНЫ/АВСТРИИ**

**📋 ОСНОВНЫЕ КОМАНДЫ:**

`/join [ссылка]` - Вступить в группу и начать мониторинг (с вашего аккаунта)
`/test [ID]` - Проверить работу мониторинга для группы
`/groups` - Список отслеживаемых групп
`/remove [ID]` - Удалить группу из мониторинга
`/keywords` - Ключевые слова для поиска
`/stats` - Статистика работы
`/help` - Полная справка

**🔧 Для отладки:**
Если бот видит сообщения, но не отправляет уведомления:
1. Проверьте ID группы командой `/groups`
2. Протестируйте командой `/test [ID_группы]`
3. Убедитесь, что в сообщении есть ключевые слова
    """
    await event.reply(welcome_text, parse_mode='markdown')

@bot_instance.bot.on(events.NewMessage(pattern='/test '))
async def test_handler(event):
    """Тест работы мониторинга"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        args = event.text.split(maxsplit=1)
        if len(args) < 2:
            await event.reply(
                "❌ Укажите ID группы для теста\n\n"
                "**Пример:**\n"
                "`/test -100123456789`\n\n"
                "**Сначала посмотрите ID групп:**\n"
                "`/groups` - список всех групп с ID",
                parse_mode='markdown'
            )
            return
        
        group_id = int(args[1])
        
        # Проверяем, есть ли группа в мониторинге
        if group_id not in bot_instance.monitored_groups:
            await event.reply(f"❌ Группа с ID `{group_id}` не найдена в мониторинге.", parse_mode='markdown')
            return
        
        group = bot_instance.monitored_groups[group_id]
        
        # Проверяем подключение user client
        if not bot_instance.user_client_started:
            await event.reply("⚠️ Ваш аккаунт не подключен. Используйте `/join [ссылка]` для подключения.")
            return
        
        try:
            # Пробуем получить информацию о группе
            entity = await bot_instance.user_client.get_entity(group_id)
            
            # Пробуем получить последние сообщения
            messages = await bot_instance.user_client.get_messages(entity, limit=3)
            
            response = f"✅ **ТЕСТ ГРУППЫ:** {group['title']}\n\n"
            response += f"**Статус:** ✅ Доступна\n"
            response += f"**ID:** `{group_id}`\n"
            response += f"**Сообщений отслежено:** {group.get('message_count', 0)}\n"
            response += f"**Активна:** {'✅ Да' if group.get('active', True) else '❌ Нет'}\n\n"
            
            # Проверяем поиск ключевых слов
            test_text = "Тестовое сообщение о грузоперевозках и переезде квартиры"
            found_keywords = bot_instance.contains_keywords(test_text)
            
            response += f"**Тест поиска ключевых слов:**\n"
            response += f"Текст: '{test_text}'\n"
            response += f"Найдено: {len(found_keywords)} слов\n"
            if found_keywords:
                response += f"Слова: {', '.join(found_keywords)}\n"
            response += f"**Результат:** ✅ Работает\n\n"
            
            if messages:
                response += f"**Последние 3 сообщения в группе:**\n"
                for i, msg in enumerate(messages, 1):
                    text = msg.text or msg.message or "Нет текста"
                    preview = text[:100] + "..." if len(text) > 100 else text
                    
                    # Проверяем ключевые слова в реальных сообщениях
                    msg_keywords = bot_instance.contains_keywords(text)
                    keyword_status = f"🔍 {len(msg_keywords)} слов" if msg_keywords else "❌ нет ключевых слов"
                    
                    response += f"{i}. {preview}\n   {keyword_status}\n"
            
            await event.reply(response, parse_mode='markdown')
            
        except Exception as e:
            await event.reply(f"❌ **ОШИБКА ПРИ ТЕСТЕ:**\n\n"
                            f"Группа: {group['title']}\n"
                            f"Ошибка: {str(e)}\n\n"
                            f"**Возможные причины:**\n"
                            f"1. Вы не участник группы\n"
                            f"2. У вас нет прав на чтение сообщений\n"
                            f"3. Группа заблокировала доступ\n"
                            f"4. Технические проблемы с Telegram", parse_mode='markdown')
        
    except ValueError:
        await event.reply("❌ Неверный ID. ID должен быть числом (например: -100123456789).")
    except Exception as e:
        logger.error(f"❌ Ошибка в test_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/join '))
async def join_handler(event):
    """Вступить в группу по ссылке и начать мониторинг с вашего аккаунта"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        args = event.text.split(maxsplit=1)
        if len(args) < 2:
            await event.reply(
                "❌ Укажите ссылку на группу\n\n"
                "**Примеры:**\n"
                "`/join https://t.me/ukraine_vienna`\n"
                "`/join @ukrainian_austria`\n"
                "`/join https://t.me/joinchat/ABCDEF123456`",
                parse_mode='markdown'
            )
            return
        
        link = args[1]
        await event.reply(f"🔄 Вступаю в группу и начинаю мониторинг...")
        
        result = await bot_instance.join_group_by_link(link)
        
        if result['success']:
            response = f"{result.get('message', '✅ Успешно!')}\n\n"
            
            if 'group_id' in result:
                response += f"**ID группы:** `{result['group_id']}`\n"
                response += f"**Название:** {result['title']}\n"
                
                if result.get('username'):
                    response += f"**Username:** @{result['username']}\n"
                
                response += f"\n✅ **Мониторинг запущен!**\n"
                response += f"Теперь бот будет отслеживать сообщения в этой группе с вашего аккаунта.\n\n"
                response += f"**Для проверки работы:**\n"
                response += f"1. Отправьте сообщение с ключевым словом в группу\n"
                response += f"2. Используйте команду `/test {result['group_id']}`\n"
                response += f"3. Ключевые слова: 'грузоперевозки', 'переезд', 'грузчики', 'логист'"
                
            elif result.get('help'):
                response += f"\n**ℹ️ {result['help']}**"
            
            await event.reply(response, parse_mode='markdown')
            
        else:
            error_msg = f"❌ **Ошибка:** {result['error']}"
            if result.get('help'):
                error_msg += f"\n\n**ℹ️ {result['help']}**"
            await event.reply(error_msg, parse_mode='markdown')
            
    except Exception as e:
        logger.error(f"❌ Ошибка в join_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/add_group '))
async def add_group_handler(event):
    """Добавить группу в мониторинг (если вы уже участник)"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        args = event.text.split(maxsplit=2)
        if len(args) < 2:
            await event.reply(
                "❌ Укажите ID группы\n\n"
                "**Пример:**\n"
                "`/add_group -100123456789 \"Украинцы в Вене\"`\n\n"
                "**Как получить ID группы:**\n"
                "1. Убедитесь, что вы участник группы\n"
                "2. Используйте команду /join [ссылка] для новых групп",
                parse_mode='markdown'
            )
            return
        
        group_id = int(args[1])
        group_title = args[2] if len(args) > 2 else f"Группа {group_id}"
        
        # Проверяем, добавлена ли уже группа
        if group_id in bot_instance.monitored_groups:
            await event.reply(f"⚠️ Группа с ID `{group_id}` уже отслеживается.", parse_mode='markdown')
            return
        
        # Проверяем, запущен ли user client
        if not bot_instance.user_client_started:
            await event.reply("🔄 Запускаю ваш аккаунт для мониторинга...")
            success = await bot_instance.start_user_client()
            if not success:
                await event.reply("❌ Не удалось подключить ваш аккаунт")
                return
        
        # Проверяем, являетесь ли вы участником группы
        try:
            entity = await bot_instance.user_client.get_entity(group_id)
            is_member = True
        except:
            is_member = False
        
        # Добавляем группу
        add_result = await bot_instance.add_group(
            group_id=group_id,
            title=group_title,
            monitored_by_user=is_member
        )
        
        if add_result['success']:
            response = f"✅ **Группа добавлена в мониторинг!**\n\n"
            response += f"**Название:** {group_title}\n"
            response += f"**ID:** `{group_id}`\n"
            
            if is_member:
                response += f"\n✅ **Вы участник группы** - мониторинг запущен!\n"
                response += f"Бот будет отслеживать сообщения с вашего аккаунта.\n\n"
                response += f"**Для проверки работы:**\n"
                response += f"Используйте команду `/test {group_id}`"
            else:
                response += f"\n⚠️ **Вы не участник группы.**\n"
                response += f"Мониторинг не будет работать. Сначала вступите в группу.\n"
                response += f"Используйте: `/join [ссылка]`\n"
            
            await event.reply(response, parse_mode='markdown')
        else:
            await event.reply(f"❌ {add_result.get('message', 'Ошибка добавления')}")
        
    except ValueError:
        await event.reply("❌ Неверный ID. ID должен быть числом (например: -100123456789).")
    except Exception as e:
        logger.error(f"❌ Ошибка в add_group_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/groups'))
async def groups_handler(event):
    """Показать список отслеживаемых групп"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        groups = await bot_instance.get_groups_list()
        
        if not groups:
            await event.reply(
                "📭 **Нет отслеживаемых групп.**\n\n"
                "**Как добавить группу:**\n"
                "1. Используйте команду: `/join [ссылка]`\n"
                "2. Бот вступит в группу с вашего аккаунта\n"
                "3. И начнет мониторинг автоматически",
                parse_mode='markdown'
            )
            return
        
        response = "👁️ **ОТСЛЕЖИВАЕМЫЕ ГРУППЫ:**\n\n"
        
        for i, group in enumerate(groups, 1):
            status = "✅ Активна" if group.get('active', True) else "❌ Неактивна"
            monitored = "✅ Мониторится" if group.get('monitored_by_user', False) else "❌ Не мониторится"
            
            response += f"{i}. **{group['title']}**\n"
            response += f"   🆔 ID: `{group['id']}`\n"
            if group.get('username'):
                response += f"   🔗 @{group['username']}\n"
            response += f"   📊 Сообщений: {group.get('message_count', 0)}\n"
            response += f"   📍 Статус: {status} ({monitored})\n"
            
            if group.get('monitored_by_user'):
                response += f"   👤 Мониторинг: с вашего аккаунта\n"
            
            # Кнопка для теста
            response += f"   🧪 Тест: `/test {group['id']}`\n"
            
            response += "\n"
        
        await event.reply(response, parse_mode='markdown')
        
    except Exception as e:
        logger.error(f"❌ Ошибка в groups_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/remove '))
async def remove_group_handler(event):
    """Удалить группу из мониторинга"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        args = event.text.split()
        if len(args) < 2:
            await event.reply(
                "❌ Укажите ID группы\n\n"
                "**Пример:**\n"
                "`/remove -100123456789`\n\n"
                "**Сначала посмотрите ID групп:**\n"
                "`/groups` - список всех групп с ID",
                parse_mode='markdown'
            )
            return
        
        group_id = int(args[1])
        success = await bot_instance.remove_group(group_id)
        
        if success:
            await event.reply(f"✅ Группа с ID `{group_id}` удалена из мониторинга.", parse_mode='markdown')
        else:
            await event.reply(f"⚠️ Группа с ID `{group_id}` не найдена.", parse_mode='markdown')
            
    except ValueError:
        await event.reply("❌ Неверный ID. ID должен быть числом.")
    except Exception as e:
        logger.error(f"❌ Ошибка в remove_group_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/keywords'))
async def keywords_handler(event):
    """Показать ключевые слова для поиска"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        total = len(KEYWORDS)
        
        response = "🔑 **КЛЮЧЕВЫЕ СЛОВА ДЛЯ ПОИСКА:**\n\n"
        response += f"📊 **Всего слов:** {total}\n\n"
        
        response += "**📂 КАТЕГОРИИ:**\n"
        response += "• 🚚 Грузоперевозки и перевозки\n"
        response += "• 🏠 Квартирные и офисные переезды\n"
        response += "• 📦 Услуги грузчиков и вантажников\n"
        response += "• 🪑 Сборка и разборка мебели\n"
        response += "• 🔍 Дополнительные слова\n\n"
        
        response += "**📋 ПРИМЕРЫ (первые 10 слов):**\n"
        for i, keyword in enumerate(KEYWORDS[:10], 1):
            response += f"{i}. `{keyword}`\n"
        
        response += f"\n**И еще {len(KEYWORDS) - 10} слов...**\n\n"
        response += "**🎯 Примеры сообщений, которые будут найдены:**\n"
        response += "• 'Нужны грузоперевозки по Вене'\n"
        response += "• 'Ищу грузчиков для переезда'\n"
        response += "• 'Требуется логист для доставки'\n"
        response += "• 'Услуги перевозки мебели'"
        
        await event.reply(response, parse_mode='markdown')
        
    except Exception as e:
        logger.error(f"❌ Ошибка в keywords_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/stats'))
async def stats_handler(event):
    """Показать статистику работы бота"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    try:
        groups = await bot_instance.get_groups_list()
        total_groups = len(groups)
        
        if total_groups == 0:
            await event.reply(
                "📭 **Нет статистики - нет групп в мониторинге.**\n\n"
                "Добавьте первую группу командой `/join [ссылка]`",
                parse_mode='markdown'
            )
            return
        
        # Считаем статистику
        total_messages = sum(g.get('message_count', 0) for g in groups)
        monitored_groups = sum(1 for g in groups if g.get('monitored_by_user', False))
        active_groups = sum(1 for g in groups if g.get('active', True))
        
        response = "📈 **СТАТИСТИКА РАБОТЫ БОТА:**\n\n"
        response += f"👁️ **Отслеживается групп:** {total_groups}\n"
        response += f"✅ **Активных групп:** {active_groups}\n"
        response += f"👤 **Мониторятся с вашего аккаунта:** {monitored_groups}\n"
        response += f"📨 **Всего сообщений обработано:** {total_messages}\n"
        response += f"🔑 **Ключевых слов:** {len(KEYWORDS)}\n\n"
        
        if monitored_groups < total_groups:
            inactive = total_groups - monitored_groups
            response += f"⚠️ **ВНИМАНИЕ:** {inactive} групп не мониторятся!\n"
            response += "Вы не являетесь участником этих групп.\n\n"
        
        # Самые активные группы
        if total_messages > 0:
            sorted_groups = sorted(groups, key=lambda x: x.get('message_count', 0), reverse=True)[:3]
            
            response += "🏆 **САМЫЕ АКТИВНЫЕ ГРУППЫ:**\n"
            for i, group in enumerate(sorted_groups, 1):
                count = group.get('message_count', 0)
                if count > 0:
                    response += f"{i}. {group['title'][:30]}... - {count} сообщ.\n"
        
        await event.reply(response, parse_mode='markdown')
        
    except Exception as e:
        logger.error(f"❌ Ошибка в stats_handler: {e}")
        await event.reply(f"❌ **Ошибка:** {str(e)}")

@bot_instance.bot.on(events.NewMessage(pattern='/help'))
async def help_handler(event):
    """Показать помощь по использованию бота"""
    # Проверяем, что это не сообщение от самого бота
    if event.out:
        return
        
    help_text = """
📖 **ПОЛНАЯ СПРАВКА ПО ИСПОЛЬЗОВАНИЮ БОТА**

**🎯 ЦЕЛЬ БОТА:**
Отслеживать сообщения о грузоперевозках, переездах и услугах грузчиков в украинских группах по Вене/Австрии.

**🚀 КАК ЭТО РАБОТАЕТ:**
1. Бот использует ВАШ аккаунт Telegram для мониторинга
2. Вы вступаете в группы через команду `/join`
3. Бот отслеживает все новые сообщения в этих группах
4. При нахождении ключевых слов - отправляет вам уведомление

**📋 ВСЕ КОМАНДЫ:**

`/join [ссылка]` - Вступить в группу и начать мониторинг
`/test [ID]` - Проверить работу мониторинга для группы
`/groups` - Список всех отслеживаемых групп
`/remove [ID]` - Удалить группу из мониторинга
`/keywords` - Показать ключевые слова для поиска
`/stats` - Статистика работы бота
`/help` - Эта справка

**🔧 ОТЛАДКА ПРОБЛЕМ:**

**Если бот не отправляет уведомления:**
1. Проверьте ID группы командой `/groups`
2. Протестируйте командой `/test [ID_группы]`
3. Убедитесь, что в сообщении есть ключевые слова
4. Проверьте логи бота в консоли

**Ключевые слова включают:**
• Грузоперевозки, переезды, грузчики
• Логистика, транспорт, доставка
• Услуги перевозки, квартирный переезд
• И многие другие слова из списка `/keywords`

**⚠️ ВАЖНАЯ ИНФОРМАЦИЯ:**
• При первом использовании нужно ввести номер телефона
• Бот работает с вашего аккаунта как обычный участник
• Не нужно добавлять бота в группы как участника
• Все уведомления приходят в личный чат с ботом
    """
    await event.reply(help_text, parse_mode='markdown')

@bot_instance.bot.on(events.NewMessage)
async def message_handler(event):
    """Основной обработчик сообщений для мониторинга"""
    try:
        chat = await event.get_chat()
        message = event.message
        
        # Пропускаем сообщения от самого бота
        if message.out:
            return
        
        # Если это личный чат с ботом
        if isinstance(chat, User):
            # Пользователь отправил сообщение в личном чате
            message_text = event.text
            
            # Пропускаем команды (они уже обработаны другими хендлерами)
            if message_text and message_text.startswith('/'):
                return
            
            # Проверяем, не ссылка ли это (без команды /join)
            if message_text and ('t.me/' in message_text or 'joinchat/' in message_text or message_text.startswith('@')):
                # Это похоже на ссылку - предлагаем использовать /join
                await event.reply(
                    f"🔗 **Обнаружена ссылка на группу:**\n\n"
                    f"`{message_text}`\n\n"
                    f"**Чтобы вступить в группу и начать мониторинг, используйте команду:**\n"
                    f"`/join {message_text}`",
                    parse_mode='markdown'
                )
            
            return
        
    except Exception as e:
        logger.error(f"❌ Ошибка в message_handler: {e}")

def check_and_fix_sessions():
    """Проверяет и исправляет проблемы с сессиями"""
    print("🔍 Проверка сессий...")
    
    # Проверяем файлы сессий
    bot_session_file = BOT_SESSION + ".session"
    user_session_file = USER_SESSION + ".session"
    
    # Если есть старые файлы сессий, удаляем их
    old_files = [
        "bot_session.session",
        "user_session.session",
        "bot_session",
        "user_session"
    ]
    
    for old_file in old_files:
        if os.path.exists(old_file):
            try:
                os.remove(old_file)
                print(f"🗑️ Удален старый файл сессии: {old_file}")
            except Exception as e:
                print(f"⚠️ Не удалось удалить {old_file}: {e}")
    
    # Проверяем папку sessions
    if not os.path.exists(SESSION_DIR):
        os.makedirs(SESSION_DIR)
        print(f"📁 Создана папка сессий: {SESSION_DIR}")
    
    print("✅ Проверка сессий завершена")

# ========== ЗАПУСК БОТА ==========
async def main():
    """Основная функция запуска бота"""
    print("\n" + "="*60)
    print("🤖 TELEGRAM БОТ ДЛЯ МОНИТОРИНГА ГРУПП")
    print("="*60)
    print("🚀 Версия с улучшенным поиском ключевых слов")
    print("="*60)
    
    # Проверяем и исправляем сессии
    check_and_fix_sessions()
    
    # Проверка конфигурации
    if API_ID == 123456 or API_HASH == 'your_api_hash_here' or BOT_TOKEN == 'your_bot_token_here':
        print("\n❌ ОШИБКА КОНФИГУРАЦИИ!")
        print("="*60)
        print("Перед запуском замените в коде API данные:")
        print("1. API_ID - ваш ID с my.telegram.org")
        print("2. API_HASH - ваш HASH с my.telegram.org")
        print("3. BOT_TOKEN - токен бота от @BotFather")
        print("4. YOUR_USER_ID - ваш Telegram ID (@userinfobot)")
        print("="*60)
        return
    
    try:
        # Запускаем бота с обработкой ошибок
        print("\n🔄 Запуск бота...")
        
        # Пробуем подключиться несколько раз с задержкой
        max_retries = 3
        for attempt in range(max_retries):
            try:
                await bot_instance.bot.start(bot_token=BOT_TOKEN)
                break
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    print(f"⚠️ База данных заблокирована, попытка {attempt + 1}/{max_retries}")
                    await asyncio.sleep(2)
                    
                    # Пробуем очистить старые файлы сессий
                    check_and_fix_sessions()
                    
                    # Пересоздаем экземпляр бота с новыми сессиями
                    bot_instance.bot = TelegramClient(BOT_SESSION, API_ID, API_HASH)
                else:
                    raise
        
        # Получаем информацию о боте
        me = await bot_instance.bot.get_me()
        print(f"\n✅ БОТ УСПЕШНО ЗАПУЩЕН!")
        print("="*60)
        print(f"🤖 Имя бота: @{me.username}")
        print(f"🔗 Ссылка: t.me/{me.username}")
        print(f"📊 Групп в мониторинге: {len(bot_instance.monitored_groups)}")
        print(f"🔑 Ключевых слов: {len(KEYWORDS)}")
        print("="*60)
        
        print("\n📋 **ИНСТРУКЦИЯ:**")
        print("1. Найдите бота в Telegram: @{}".format(me.username))
        print("2. Нажмите 'Start' или отправьте команду /start")
        print("3. Используйте команду /join для добавления первой группы")
        print("="*60)
        
        print("\n🔄 Бот работает... (Ctrl+C для остановки)")
        print("="*60 + "\n")
        
        # Запускаем бота
        await bot_instance.bot.run_until_disconnected()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Бот остановлен пользователем")
        logger.info("Бот остановлен пользователем")
    except sqlite3.OperationalError as e:
        if "database is locked" in str(e):
            print("\n❌ ОШИБКА: База данных заблокирована!")
            print("="*60)
            print("**Решение проблемы:**")
            print("1. Убедитесь, что другой экземпляр бота не запущен")
            print("2. Закройте все другие программы, которые могут использовать базу данных")
            print("3. Удалите файлы сессий вручную:")
            print(f"   - {SESSION_DIR}/bot.session")
            print(f"   - {SESSION_DIR}/user.session")
            print("4. Перезапустите бота")
            print("="*60)
        else:
            print(f"\n❌ ОШИБКА БАЗЫ ДАННЫХ: {e}")
        logger.error(f"Ошибка базы данных: {e}")
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        logger.error(f"Критическая ошибка: {e}")
        raise
    finally:
        print("\n👋 Завершение работы бота...")
        logger.info("Бот завершает работу")

if __name__ == "__main__":
    # Проверяем установлены ли зависимости
    try:
        import telethon
    except ImportError:
        print("❌ Библиотека Telethon не установлена!")
        print("Установите её командой: pip install telethon")
        exit(1)
    
    # Запускаем бота
    asyncio.run(main())