import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from .models import Product, Order, User, Category, Supplier, Manufacturer, PickupPoint, OrderItem, Role


def get_current_user(request):
    """Get the currently logged-in user from session."""
    user_id = request.session.get('user_id')
    if user_id:
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            pass
    return None


def login_view(request):
    if request.method == 'POST':
        login = request.POST.get('login', '').strip()
        password = request.POST.get('password', '').strip()
        try:
            user = User.objects.get(login=login, password=password)
            request.session['user_id'] = user.id
            return redirect('products')
        except User.DoesNotExist:
            messages.error(request, 'Неверный логин или пароль. Проверьте введённые данные.')
    return render(request, 'store/login.html')


def logout_view(request):
    request.session.flush()
    return redirect('login')


def guest_products(request):
    products = Product.objects.select_related('category', 'supplier', 'manufacturer').all()
    return render(request, 'store/product_list.html', {
        'products': products,
        'current_user': None,
        'is_guest': True,
        'title': 'Товары — Гость',
    })


def product_list(request):
    current_user = get_current_user(request)
    if not current_user:
        return redirect('login')

    products = Product.objects.select_related('category', 'supplier', 'manufacturer').all()

    # Managers and admins get search/filter/sort
    if current_user.role in (Role.MANAGER, Role.ADMIN):
        search = request.GET.get('search', '').strip()
        supplier_filter = request.GET.get('supplier', '')
        sort = request.GET.get('sort', '')

        if search:
            products = products.filter(
                Q(name__icontains=search) |
                Q(article__icontains=search) |
                Q(description__icontains=search) |
                Q(category__name__icontains=search) |
                Q(manufacturer__name__icontains=search) |
                Q(supplier__name__icontains=search)
            )
        if supplier_filter:
            products = products.filter(supplier__id=supplier_filter)
        if sort == 'stock_asc':
            products = products.order_by('stock')
        elif sort == 'stock_desc':
            products = products.order_by('-stock')

        suppliers = Supplier.objects.all()
        return render(request, 'store/product_list.html', {
            'products': products,
            'current_user': current_user,
            'suppliers': suppliers,
            'search': search,
            'supplier_filter': supplier_filter,
            'sort': sort,
            'title': 'Товары',
        })

    # Clients see all without filter/search
    return render(request, 'store/product_list.html', {
        'products': products,
        'current_user': current_user,
        'title': 'Товары',
    })


def product_add(request):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён. Только администратор может добавлять товары.')
        return redirect('products')

    if request.method == 'POST':
        error = _save_product(request, None)
        if not error:
            messages.success(request, 'Товар успешно добавлен.')
            return redirect('products')
        messages.error(request, error)

    categories = Category.objects.all()
    suppliers = Supplier.objects.all()
    manufacturers = Manufacturer.objects.all()
    # Auto-calculate next ID
    next_id = (Product.objects.order_by('-id').first().id + 1) if Product.objects.exists() else 1

    return render(request, 'store/product_form.html', {
        'current_user': current_user,
        'categories': categories,
        'suppliers': suppliers,
        'manufacturers': manufacturers,
        'next_id': next_id,
        'title': 'Добавить товар',
    })


def product_edit(request, pk):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён. Только администратор может редактировать товары.')
        return redirect('products')

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        error = _save_product(request, product)
        if not error:
            messages.success(request, 'Товар успешно обновлён.')
            return redirect('products')
        messages.error(request, error)

    categories = Category.objects.all()
    suppliers = Supplier.objects.all()
    manufacturers = Manufacturer.objects.all()
    return render(request, 'store/product_form.html', {
        'product': product,
        'current_user': current_user,
        'categories': categories,
        'suppliers': suppliers,
        'manufacturers': manufacturers,
        'title': 'Редактировать товар',
    })


def _save_product(request, product):
    """Validate and save product. Returns error string or None on success."""
    name = request.POST.get('name', '').strip()
    article = request.POST.get('article', '').strip()
    unit = request.POST.get('unit', 'шт.').strip()
    price_str = request.POST.get('price', '').strip()
    discount_str = request.POST.get('discount', '0').strip()
    stock_str = request.POST.get('stock', '0').strip()
    description = request.POST.get('description', '').strip()
    category_id = request.POST.get('category')
    supplier_id = request.POST.get('supplier')
    manufacturer_id = request.POST.get('manufacturer')

    if not name:
        return 'Наименование товара обязательно для заполнения.'
    if not article:
        return 'Артикул обязателен для заполнения.'
    try:
        price = float(price_str.replace(',', '.'))
        if price < 0:
            return 'Цена не может быть отрицательной.'
    except ValueError:
        return 'Некорректное значение цены. Введите число.'
    try:
        stock = int(stock_str)
        if stock < 0:
            return 'Количество на складе не может быть отрицательным.'
    except ValueError:
        return 'Некорректное значение количества. Введите целое число.'
    try:
        discount = int(discount_str)
        if discount < 0 or discount > 100:
            return 'Скидка должна быть от 0 до 100.'
    except ValueError:
        return 'Некорректное значение скидки.'

    # Check article uniqueness
    qs = Product.objects.filter(article=article)
    if product:
        qs = qs.exclude(pk=product.pk)
    if qs.exists():
        return f'Товар с артикулом {article} уже существует.'

    if not product:
        product = Product()

    product.name = name
    product.article = article
    product.unit = unit
    product.price = price
    product.discount = discount
    product.stock = stock
    product.description = description

    if category_id:
        product.category_id = category_id
    if supplier_id:
        product.supplier_id = supplier_id
    if manufacturer_id:
        product.manufacturer_id = manufacturer_id

    # Handle image upload
    if 'image' in request.FILES:
        # Delete old image if replacing
        if product.image:
            old_path = product.image.path
            if os.path.exists(old_path):
                os.remove(old_path)
        product.image = request.FILES['image']

    product.save()

    # Resize image to 300x200 if needed
    if product.image:
        try:
            from PIL import Image
            img_path = product.image.path
            with Image.open(img_path) as img:
                img = img.resize((300, 200))
                img.save(img_path)
        except Exception:
            pass

    return None


def product_delete(request, pk):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён.')
        return redirect('products')

    product = get_object_or_404(Product, pk=pk)

    # Check if product is in any order
    if OrderItem.objects.filter(product=product).exists():
        messages.error(request, f'Нельзя удалить товар "{product.name}": он присутствует в заказах.')
        return redirect('products')

    if request.method == 'POST':
        # Delete image file
        if product.image:
            img_path = product.image.path
            if os.path.exists(img_path):
                os.remove(img_path)
        product.delete()
        messages.success(request, 'Товар успешно удалён.')
        return redirect('products')

    return render(request, 'store/product_confirm_delete.html', {
        'product': product,
        'current_user': current_user,
        'title': 'Удалить товар',
    })


def order_list(request):
    current_user = get_current_user(request)
    if not current_user or current_user.role not in (Role.MANAGER, Role.ADMIN):
        messages.error(request, 'Доступ запрещён.')
        return redirect('products')

    orders = Order.objects.select_related('pickup_point', 'client').prefetch_related('items__product').all()
    return render(request, 'store/order_list.html', {
        'orders': orders,
        'current_user': current_user,
        'title': 'Заказы',
    })


def order_add(request):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён.')
        return redirect('orders')

    if request.method == 'POST':
        error = _save_order(request, None)
        if not error:
            messages.success(request, 'Заказ успешно добавлен.')
            return redirect('order_list')
        messages.error(request, error)

    context = _order_form_context(current_user, None, 'Добавить заказ')
    return render(request, 'store/order_form.html', context)


def order_edit(request, pk):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён.')
        return redirect('orders')

    order = get_object_or_404(Order, pk=pk)

    if request.method == 'POST':
        error = _save_order(request, order)
        if not error:
            messages.success(request, 'Заказ успешно обновлён.')
            return redirect('order_list')
        messages.error(request, error)

    context = _order_form_context(current_user, order, 'Редактировать заказ')
    return render(request, 'store/order_form.html', context)


def _order_form_context(current_user, order, title):
    next_num = (Order.objects.order_by('-order_number').first().order_number + 1) if Order.objects.exists() else 1
    return {
        'order': order,
        'current_user': current_user,
        'users': User.objects.filter(role=Role.CLIENT),
        'pickup_points': PickupPoint.objects.all(),
        'products': Product.objects.all(),
        'status_choices': Order.STATUS_CHOICES,
        'next_num': next_num,
        'title': title,
    }


def _save_order(request, order):
    order_number_str = request.POST.get('order_number', '').strip()
    order_date = request.POST.get('order_date') or None
    delivery_date = request.POST.get('delivery_date') or None
    pickup_point_id = request.POST.get('pickup_point') or None
    client_id = request.POST.get('client') or None
    pickup_code_str = request.POST.get('pickup_code', '').strip()
    status = request.POST.get('status', 'new')

    try:
        order_number = int(order_number_str)
    except ValueError:
        return 'Некорректный номер заказа.'

    qs = Order.objects.filter(order_number=order_number)
    if order:
        qs = qs.exclude(pk=order.pk)
    if qs.exists():
        return f'Заказ с номером {order_number} уже существует.'

    if not order:
        order = Order()

    order.order_number = order_number
    order.order_date = order_date
    order.delivery_date = delivery_date
    order.pickup_point_id = pickup_point_id
    order.client_id = client_id
    order.pickup_code = int(pickup_code_str) if pickup_code_str.isdigit() else None
    order.status = status
    order.save()

    # Save order items
    order.items.all().delete()
    product_ids = request.POST.getlist('product_id')
    quantities = request.POST.getlist('quantity')
    for pid, qty in zip(product_ids, quantities):
        if pid and qty:
            try:
                OrderItem.objects.create(order=order, product_id=int(pid), quantity=int(qty))
            except Exception:
                pass

    return None


def order_delete(request, pk):
    current_user = get_current_user(request)
    if not current_user or current_user.role != Role.ADMIN:
        messages.error(request, 'Доступ запрещён.')
        return redirect('order_list')

    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Заказ успешно удалён.')
        return redirect('order_list')

    return render(request, 'store/order_confirm_delete.html', {
        'order': order,
        'current_user': current_user,
        'title': 'Удалить заказ',
    })
