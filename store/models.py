from django.db import models


class Role(models.TextChoices):
    ADMIN = 'admin', 'Администратор'
    MANAGER = 'manager', 'Менеджер'
    CLIENT = 'client', 'Авторизированный клиент'
    GUEST = 'guest', 'Гость'


class User(models.Model):
    full_name = models.CharField('ФИО', max_length=200)
    login = models.CharField('Логин', max_length=200, unique=True)
    password = models.CharField('Пароль', max_length=200)
    role = models.CharField('Роль', max_length=20, choices=Role.choices, default=Role.CLIENT)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f'{self.full_name} ({self.get_role_display()})'


class PickupPoint(models.Model):
    address = models.CharField('Адрес', max_length=300)

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'

    def __str__(self):
        return self.address


class Category(models.Model):
    name = models.CharField('Название', max_length=100)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField('Название', max_length=200)

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'

    def __str__(self):
        return self.name


class Manufacturer(models.Model):
    name = models.CharField('Название', max_length=200)

    class Meta:
        verbose_name = 'Производитель'
        verbose_name_plural = 'Производители'

    def __str__(self):
        return self.name


class Product(models.Model):
    article = models.CharField('Артикул', max_length=50, unique=True)
    name = models.CharField('Наименование', max_length=200)
    unit = models.CharField('Единица измерения', max_length=20, default='шт.')
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, verbose_name='Поставщик')
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT, verbose_name='Производитель')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Категория')
    discount = models.IntegerField('Действующая скидка', default=0)
    stock = models.IntegerField('Количество на складе', default=0)
    description = models.TextField('Описание', blank=True)
    image = models.ImageField('Фото', upload_to='products/', blank=True, null=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'

    def __str__(self):
        return f'{self.article} - {self.name}'

    def discounted_price(self):
        if self.discount > 0:
            return round(float(self.price) * (1 - self.discount / 100), 2)
        return None


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('completed', 'Завершен'),
        ('cancelled', 'Отменен'),
    ]

    order_number = models.IntegerField('Номер заказа', unique=True)
    order_date = models.DateField('Дата заказа', null=True, blank=True)
    delivery_date = models.DateField('Дата доставки', null=True, blank=True)
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT, verbose_name='Пункт выдачи', null=True, blank=True)
    client = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name='Клиент', null=True, blank=True)
    pickup_code = models.IntegerField('Код для получения', null=True, blank=True)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='new')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'

    def __str__(self):
        return f'Заказ №{self.order_number}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    quantity = models.IntegerField('Количество', default=1)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.product.name} x{self.quantity}'
