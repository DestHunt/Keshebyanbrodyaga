import pandas as pd
import os
from django.core.management.base import BaseCommand
from store.models import User, Product, Category, Supplier, Manufacturer, PickupPoint, Order, OrderItem, Role


class Command(BaseCommand):
    help = 'Import data from Excel files'

    def handle(self, *args, **options):
        base = '/mnt/user-data/uploads'

        # Import users
        df = pd.read_excel(f'{base}/user_import.xlsx')
        role_map = {
            'Администратор': Role.ADMIN,
            'Менеджер': Role.MANAGER,
            'Авторизированный клиент': Role.CLIENT,
        }
        for _, row in df.iterrows():
            role = role_map.get(str(row['Роль сотрудника']).strip(), Role.CLIENT)
            User.objects.get_or_create(login=str(row['Логин']).strip(), defaults={
                'full_name': str(row['ФИО']).strip(),
                'password': str(row['Пароль']).strip(),
                'role': role,
            })
        self.stdout.write(f'Users imported: {User.objects.count()}')

        # Import pickup points
        df = pd.read_excel(f'{base}/Пункты_выдачи_import.xlsx', header=None)
        for _, row in df.iterrows():
            addr = str(row[0]).strip()
            if addr and addr != 'nan':
                PickupPoint.objects.get_or_create(address=addr)
        self.stdout.write(f'Pickup points imported: {PickupPoint.objects.count()}')

        # Import products
        df = pd.read_excel(f'{base}/Tovar.xlsx')
        for _, row in df.iterrows():
            cat, _ = Category.objects.get_or_create(name=str(row['Категория товара']).strip())
            sup, _ = Supplier.objects.get_or_create(name=str(row['Поставщик']).strip())
            mfr, _ = Manufacturer.objects.get_or_create(name=str(row['Производитель']).strip())
            photo = str(row['Фото']).strip() if str(row['Фото']) != 'nan' else ''
            image_path = f'products/{photo}' if photo else ''
            Product.objects.get_or_create(article=str(row['Артикул']).strip(), defaults={
                'name': str(row['Наименование товара']).strip(),
                'unit': str(row['Единица измерения']).strip(),
                'price': float(row['Цена']),
                'supplier': sup,
                'manufacturer': mfr,
                'category': cat,
                'discount': int(row['Действующая скидка']) if not pd.isna(row['Действующая скидка']) else 0,
                'stock': int(row['Кол-во на складе']) if not pd.isna(row['Кол-во на складе']) else 0,
                'description': str(row['Описание товара']).strip() if str(row['Описание товара']) != 'nan' else '',
                'image': image_path,
            })
        self.stdout.write(f'Products imported: {Product.objects.count()}')

        # Import orders
        df = pd.read_excel(f'{base}/Заказ_import.xlsx')
        pickup_points = list(PickupPoint.objects.all())
        status_map = {'Завершен': 'completed', 'Новый': 'new', 'Отменен': 'cancelled'}
        for _, row in df.iterrows():
            try:
                order_num = int(row['Номер заказа'])
                # Parse order date
                try:
                    order_date = pd.to_datetime(row['Дата заказа'], errors='coerce')
                    order_date = order_date.date() if not pd.isna(order_date) else None
                except Exception:
                    order_date = None
                try:
                    delivery_date = pd.to_datetime(row['Дата доставки'], errors='coerce')
                    delivery_date = delivery_date.date() if not pd.isna(delivery_date) else None
                except Exception:
                    delivery_date = None

                pp_idx = int(row['Адрес пункта выдачи']) - 1
                pp = pickup_points[pp_idx] if 0 <= pp_idx < len(pickup_points) else None

                # Find client by name
                client_name = str(row['ФИО авторизированного клиента']).strip()
                try:
                    client = User.objects.get(full_name=client_name)
                except User.DoesNotExist:
                    client = None

                status_raw = str(row['Статус заказа']).strip()
                status = status_map.get(status_raw, 'new')

                order, created = Order.objects.get_or_create(order_number=order_num, defaults={
                    'order_date': order_date,
                    'delivery_date': delivery_date,
                    'pickup_point': pp,
                    'client': client,
                    'pickup_code': int(row['Код для получения']) if not pd.isna(row['Код для получения']) else None,
                    'status': status,
                })

                if created:
                    # Parse items: "А112Т4, 2, F635R4, 2"
                    items_str = str(row['Артикул заказа']).strip()
                    parts = [p.strip() for p in items_str.split(',')]
                    i = 0
                    while i < len(parts) - 1:
                        article = parts[i]
                        try:
                            qty = int(parts[i + 1])
                            product = Product.objects.filter(article=article).first()
                            if product:
                                OrderItem.objects.create(order=order, product=product, quantity=qty)
                        except (ValueError, IndexError):
                            pass
                        i += 2
            except Exception as e:
                self.stdout.write(f'Error importing order {row.get("Номер заказа")}: {e}')

        self.stdout.write(f'Orders imported: {Order.objects.count()}')
        self.stdout.write(self.style.SUCCESS('Data import completed!'))
