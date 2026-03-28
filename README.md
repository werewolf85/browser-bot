# Browser Bot Framework

Универсальный фреймворк для автоматизации браузера на Python. Поддерживает Selenium + undetected-chromedriver, YAML-конфигурации, человеческое поведение, уведомления и Docker.

## ✨ Особенности

- **Универсальность** — описываете действия в YAML, фреймворк исполняет
- **Антидетект** — использует undetected-chromedriver, имитирует человеческое поведение
- **Гибкость** — встроенные шаблоны для любых сайтов + возможность кастомных Python-функций
- **Безопасность** — одобрение критических операций, уведомления в Telegram
- **Долговечность** — селекторы с fallback, retry на ошибки
- **Готов к деплою** — Dockerfile, docker-compose, конфиги

## 📦 Установка

### Локально

```bash
cd browser-bot
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Или через pip:

```bash
pip install -e .
```

### Docker

```bash
docker-compose up --build
```

## 🚀 Быстрый старт

### 1. Создайте конфиг YAML

Копируем шаблон:

```bash
cp sites/base.yaml sites/my_site/config.yaml
```

Редактируем `sites/my_site/config.yaml`:
- Задаём `base_url`
- Прописываем последовательность `steps` (navigate, click, type, wait_for...)
- Для каждой кнопки/поля указываем CSS-селекторы

### 2. Получите селекторы элементов

1. Откройте сайт в Chrome
2. Нажмите F12 → вкладка Elements
3. Кликните на элемент (кнопку, поле ввода)
4. В коде будет класс/ID. Примеры:

```html
<input type="email" class="input input--large" name="email">
<!-- CSS селектор: input[name="email"] или .input.input--large -->

<button class="btn btn--primary" type="submit">Войти</button>
<!-- CSS селектор: button[type='submit'] или .btn.btn--primary -->
```

### 3. Запустите воркфлоу

Локально:

```bash
python -m cli run sites/my_site/config.yaml \
  --context email=user@example.com \
  --context password=secret \
  --headless \
  --approve  # запрашивать подтверждение перед каждым шагом
```

Через Docker:

```bash
docker-compose run --rm browser-bot run sites/my_site/config.yaml \
  --context email=user@example.com \
  --context password=secret
```

## 📝 YAML-конфиг: основные действия

```yaml
name: "My Automation"
steps:
  - action: navigate
    value: "https://example.com/login"
    description: "Open login page"

  - action: type
    selector:
      css: "input[name='username']"
    value: "{{username}}"
    description: "Enter username"

  - action: type
    selector:
      css: "input[name='password']"
    value: "{{password}}"
    description: "Enter password"

  - action: click
    selector:
      css: "button[type='submit']"
    description: "Click login"

  - action: wait_for
    selector:
      css: ".dashboard"
    description: "Wait for dashboard to appear"

  - action: screenshot
    description: "Take screenshot after success"
```

### Подстановка переменных

Используйте `{{var}}` для подстановки значений из контекста (передаются через `--context` или задаются в `variables:`):

```yaml
variables:
  username: "myuser"
  password: "mypassword"

steps:
  - action: type
    selector: { css: "input[name='user']" }
    value: "{{username}}"
```

### Условные шаги

```yaml
- action: click
  selector: { css: ".logout" }
  if:
    var: "is_logged_in"
    equals: true
```

###jons:execution

```yaml
- action: script
  value: "return document.title;"
  description: "Get page title"
```

Результат сохраняется в `result` шага.

### Подтверждение операций

```yaml
- action: click
  selector: { css: ".delete-account" }
  description: "Dangerous action"
  approval: true  # спросить у пользователя перед выполнением
```

## 🛡️ Безопасность

- **Куки** — автоматически сохраняются (`save_cookies`) и загружаются (`load_cookies`)
- **Одобрение** — флаг `approval: true` запрашивает подтверждение в CLI
- **Уведомления** — после завершения (или ошибки) можно отправить Telegram-сообщение

## 🧪 Примеры

- `examples/gmail_sender.yaml` — автоматическая отправка письма через Gmail
- `sites/youdo/config.yaml` — каркас для youdo.com (задания, отклики, заказы)

## 📁 Структура проекта

```
browser-bot/
├── core/
│   ├── browser.py      # Управление Chrome (Selenium)
│   ├── actions.py      # Высокоуровневые действия
│   ├── selector.py     # Поиск элементов
│   └── workflow.py     # Исполнитель YAML
├── utils/
│   ├── human.py        # Эмуляция человека (задержки, набор с клавиатуры)
│   ├── storage.py      # Файловое хранилище
│   ├── notification.py # Telegram уведомления
│   └── logger.py       # Логгирование
├── sites/              # Конфигурации для конкретных сайтов
│   ├── base.yaml
│   └── youdo/
│       └── config.yaml
├── examples/
│   └── gmail_sender.yaml
├── data/               # Сессии, куки, скриншоты (игнорируется в git)
├── cli/
│   └── main.py         # Командная строка
├── requirements.txt
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

## 🔧 Настройка

Переменные окружения (можно в `.env`):

| Переменная                   | Описание                              |
|------------------------------|---------------------------------------|
| `BROWSER`                    | `headless` (по умолчанию) или `visible` |
| `SESSION_DIR`                | К\bigcat сессий                    |
| `COOKIES_DIR`                | Каталог для кук                       |
| `SCREENSHOTS_DIR`            | Каталог скриншотов                    |
| `TELEGRAM_BOT_TOKEN`         | Токен бота для уведомлений           |
| `TELEGRAM_CHAT_ID`           | ID чата/пользователя                 |

## 🐛 Отладка

- Включите `headless: false` в конфиге или `--no-headless`
- Логи пишутся в консоль и в `data/logs/`
- Скриншоты сохраняются после каждого `screenshot` шага
- При ошибках бот делает скриншот и останавливается (с retry)

## 📦 Деплой

```bash
docker-compose up -d
# Логи:
docker-compose logs -f browser-bot
```

Для запуска вручную (на сервере без display) используйте xvfb:

```bash
docker run --shm-size=2g -e BROWSER=headless ...
```

## 🧩 Расширение

Вы можете добавить собственные функции в контекст:

```python
from core.workflow import Workflow

def custom_parser(browser, context, step):
    # Ваш код
    return result

workflow = Workflow('config.yaml', context={'parse': custom_parser})
```

И в YAML:

```yaml
- action: parse
  value: "some_data"
```

## ⚠️ Ограничения

- Для некоторых сайтов может потребоваться отключение 2FA или использовать App Password
- Динамические классы/ID могут сломать селекторы — потребуется обновление конфига
- Очень строгие антибот-системы (например, Google) могут требовать ручного вмешательства
- Прокси, VPN, CAPTCHA — реализуются отдельно

## 📄 Лицензия

MIT

## 🤝 Внесение вклада

PR приветствуются.
