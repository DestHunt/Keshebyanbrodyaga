# Магазин обуви ООО «Обувь» — Django приложение

## Установка и запуск

### 1. Установить зависимости

```bash
pip install -r requirements.txt
```
.\venv\Scripts\Activate.ps1

### 2. Применить миграции

```bash
python manage.py migrate
```

### 3. Импортировать данные из Excel

Поместите файлы `Tovar.xlsx`, `user_import.xlsx`, `Заказ_import.xlsx`, `Пункты_выдачи_import.xlsx`
в папку `/mnt/user-data/uploads/` (или отредактируйте путь в `store/management/commands/import_data.py`).

```bash
python manage.py import_data
```

### 4. Запустить сервер

```bash
python manage.py runserver
```

Откройте в браузере: http://127.0.0.1:8000/

---

## Учётные записи (из импортированных данных)

| Роль | Логин | Пароль |
|------|-------|--------|
| Администратор | 94d5ous@gmail.com | uzWC67 |
| Администратор | uth4iz@mail.com | 2L6KZG |
| Менеджер | 1diph5e@tutanota.com | 8ntwUp |
| Клиент | 5d4zbu@tutanota.com | rwVDh9 |

---

## Структура проекта

```
shoe_store/
├── manage.py
├── requirements.txt
├── db.sqlite3              # БД SQLite (создаётся автоматически)
├── media/
│   └── products/           # Загруженные фото товаров
├── shoe_store_project/
│   ├── settings.py
│   └── urls.py
├── store/
│   ├── models.py           # Модели БД
│   ├── views.py            # Логика представлений
│   ├── urls.py             # URL-маршруты
│   └── management/
│       └── commands/
│           └── import_data.py  # Импорт из Excel
└── templates/
    └── store/
        ├── base.html
        ├── login.html
        ├── product_list.html
        ├── product_form.html
        ├── order_list.html
        └── order_form.html
```

---

## Роли пользователей

- **Гость** — просмотр товаров без фильтрации/поиска
- **Авторизированный клиент** — просмотр товаров без фильтрации/поиска
- **Менеджер** — просмотр товаров с фильтрацией/поиском/сортировкой; просмотр заказов
- **Администратор** — полный CRUD для товаров и заказов

## Цветовая схема

- Основной фон: `#FFFFFF`
- Дополнительный фон: `#7FFF00`
- Акцент: `#00FA9A`
- Скидка >15%: `#2E8B57`
- Товар отсутствует: голубой цвет строки

## Настройка PyCharm

1. Откройте папку `shoe_store` как проект в PyCharm
2. Настройте Python Interpreter (рекомендуется virtualenv)
3. В конфигурации запуска: Script = `manage.py`, параметры = `runserver`
