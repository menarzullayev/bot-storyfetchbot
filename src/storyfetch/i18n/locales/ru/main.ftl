start-welcome-greeting = Привет, { $name }!
start-returning-greeting = С возвращением, { $name }!
start-welcome-tagline = Отправьте @username — получите их stories.
start-welcome-supported-heading = Поддерживается:
start-welcome-supported-items =
    • @username
    • Ссылка на story
    • Ссылка на профиль
    • Пересланная story
start-welcome-login-line = Для приватных stories требуется подключённая Telegram-сессия.

start-welcome =
    Привет, { $name }!
    Отправьте @username — получите их stories.

    Отправьте:
    • @username

    Также поддерживается:
    • Ссылка на story
    • Ссылка на профиль
    • Пересланная story

    Для приватных stories нужна подключённая сессия. Нажмите «Access private stories» ниже.

start-returning =
    С возвращением, { $name }!
    Отправьте @username или ссылку, чтобы скачать story.

help-text =
    Story Fetch — загрузка и просмотр Telegram Stories.

    Команды:
    /start — экран приветствия
    /help — это сообщение
    /story @username — скачать последнюю story
    /watch @username — автоматически получать новые stories
    /watched — список активных подписок
    /login — подключить сессию Telegram
    /logout — отключить сессию
    /language — выбор языка

    Отправьте @username, ссылку на story, профиль или перешлите story.

story-download-started = Загружаем историю, подождите...
story-download-failed = Не удалось загрузить историю: { $reason }

progressive-first-download =
    Story сохранена.

    Следите за этим аккаунтом и получайте новые stories автоматически.
    Нужны более высокие лимиты? Доступны Premium-тарифы.

premium-cta-text =
    Premium открывает безлимитную загрузку и просмотр.

    Тарифы скоро — следите за обновлениями в канале.

story-usage = Использование: /story @username или отправьте ссылку в чат.

watch-hint =
    Watch — автоматически получать новые stories при публикации.

    Использование: /watch @username

watch-started = Теперь отслеживается { $target } — новые stories будут приходить сюда.
watch-failed = Не удалось начать отслеживание: { $reason }
watch-usage = Использование: /watch @username

watched-empty = Вы ни за кем не следите. Используйте /watch @username
watched-list =
    Активные подписки:
    { $list }

language-prompt = Выберите язык
language-set-toast = Язык обновлён
language-set = Язык изменён на { $locale }.
callback-stale-toast = Эта кнопка устарела — отправьте /start, чтобы обновить.

login-start = Отправьте номер телефона для подключения сессии.
login-contact-received = Код подтверждения отправлен на { $phone }. Введите код из Telegram ниже.
login-code-invalid = Неверный код. Попробуйте снова.
login-code-expired = ❌ Срок действия кода истёк. Отправьте /login, чтобы получить новый.
login-phone-invalid = ❌ Похоже, номер телефона неверный. Отправьте /login и попробуйте снова.
login-flood-wait = ⏳ Слишком много попыток — подождите { $reason } секунд и отправьте /login снова.
login-password-required = Требуется двухфакторный пароль. Отправьте пароль.
login-password-invalid = ❌ Неверный пароль. Попробуйте снова.
login-success = Сессия успешно подключена!
login-failed = Не удалось войти. Отправьте /login, чтобы попробовать снова.
login-already-active = У вас уже есть активная сессия. Сначала отправьте /logout.

logout-start = Отключение сессии...
logout-success = Сессия успешно отключена.
logout-no-session = Активная сессия не найдена.

command-start = Начать
command-help = Справка
command-story = Скачать story
command-watch = Следить за stories
command-watched = Список подписок
command-login = Подключить сессию
command-logout = Отключить сессию
command-language = Язык

button-access-private-stories = Access private stories
button-download-private-stories = Access private stories
button-watch-account = Следить за аккаунтом
button-premium = Premium
button-watch = Watch
button-help = Справка
button-language = Язык
button-settings = Настройки
button-account = Account
button-sessions = Сессии
button-watches = Watches
button-notifications = Notifications
button-support = Поддержка
button-back = Назад
button-downloads = Загрузки
button-billing = Платежи
button-referrals = Рефералы
button-usage = Использование
button-privacy = Конфиденциальность
button-timezone = Часовой пояс
button-service-status = Статус сервиса
button-plans = Тарифы
button-activity = Активность
button-data = Данные
button-add-session = Подключить Telegram
button-remove-session = Удалить сессию
button-reconnect-session = Переподключить
session-remove-confirm-button = Удалить
session-remove-cancel-button = Отмена
button-updates = Обновления
button-join-channel = Подписаться на канал

channel-gate-blocked =
    Чтобы скачивать или отслеживать stories, подпишитесь на канал(ы) ниже и попробуйте снова.
button-language-uz = Узбекский
button-language-ru = Русский
button-language-en = English
language-native-name = Русский
language-current-prefix = Текущий:
settings-title = Настройки
account-title = Аккаунт
account-field-username = Username
account-field-plan = План
account-field-status = Статус
account-field-session = Сессия
account-field-member-since = Участник с
account-id-prefix = ID:
account-username-missing = —
account-plan-free = Бесплатно
account-plan-premium = Premium
account-status-active = Активен
account-status-channel-gate-blocked = Не выполнено требование канала
account-status-premium-expired = Premium истёк
account-session-connected = Подключена
account-session-not-connected = Не подключена

sessions-title = Сессии
sessions-list-empty-heading = Приватные stories — тоже поддерживаются.
sessions-list-empty-tagline = Подключите свой Telegram-аккаунт, чтобы получить доступ к:
sessions-list-empty-items =
    • Stories для Close Friends
    • Stories только для контактов
    • Stories для выбранной аудитории
sessions-list-intro = Нажмите на сессию, чтобы увидеть подробности.
sessions-list-item = Сессия #{ $index } — { $status }
session-detail-title = Сессия #{ $index }
session-field-status = Статус
session-field-risk-tier = Уровень риска
session-field-capabilities = Возможности
session-field-health-score = Показатель здоровья
session-field-success-rate = Процент успеха
session-field-created-at = Создана
session-field-last-used = Последняя активность
session-field-cooldown-until = Пауза до
session-field-value-never = Никогда
session-field-value-none = Нет
session-status-active = Активна
session-status-cooldown = Пауза
session-status-disabled = Отключена
session-status-invalid = Недействительна — нужно переподключить
session-risk-tier-trusted = Доверенная
session-risk-tier-normal = Обычная
session-risk-tier-quarantine = Карантин
session-not-found = Сессия не найдена.
session-remove-confirm-title = Удалить эту сессию?
session-remove-confirm-text = Удаление сессии #{ $index } отключит её — для повторного подключения нужно будет войти снова.
session-remove-success = Сессия удалена.
session-remove-failed = Не удалось удалить сессию — возможно, её уже нет.
session-reconnect-prompt = Переподключим эту сессию — поделитесь контактом ниже.
session-add-prompt = Подключим новую сессию — поделитесь контактом ниже.

settings-account-text =
    Account

    Раздел Account скоро будет добавлен.
settings-sessions-text =
    Sessions

    Раздел Sessions скоро будет добавлен.
settings-watches-text =
    Watches

    Раздел Watches скоро будет добавлен.
settings-premium-text =
    Premium

    Раздел Premium скоро будет добавлен.
settings-notifications-text =
    Notifications

    Раздел Notifications скоро будет добавлен.
settings-downloads-text =
    Загрузки

    Раздел Загрузки скоро будет добавлен.
settings-billing-text =
    Платежи

    Раздел Платежи скоро будет добавлен.
settings-referrals-text =
    Рефералы

    Раздел Рефералы скоро будет добавлен.
settings-usage-text =
    Использование

    Раздел Использование скоро будет добавлен.
settings-privacy-text =
    Конфиденциальность

    Раздел Конфиденциальность скоро будет добавлен.
settings-timezone-text =
    Часовой пояс

    Раздел Часовой пояс скоро будет добавлен.
settings-service-status-text =
    Статус сервиса

    Раздел Статус сервиса скоро будет добавлен.
settings-plans-text =
    Тарифы

    Раздел Тарифы скоро будет добавлен.
settings-activity-text =
    Активность

    Раздел Активность скоро будет добавлен.
settings-data-management-text =
    Данные

    Раздел Данные скоро будет добавлен.
button-login = Login
button-logout = Отключить сессию
button-share-contact = Отправить контакт

contact-required = Пожалуйста, отправьте номер телефона как контакт.

button-support-faq = FAQ
button-support-telegram = Поддержка в Telegram
button-support-ticket = Заявка

support-title = Поддержка
support-telegram-text =
    Поддержка в Telegram — напишите админам:
    { $admins }
support-telegram-no-admins = (Админы поддержки не настроены)

support-ticket-subject-prompt = Отправьте короткую тему вашей заявки.
support-ticket-details-prompt = Теперь пришлите детали (что произошло, ссылки и т.д.).
support-ticket-sent-confirm = Заявка отправлена! Мы скоро ответим.
