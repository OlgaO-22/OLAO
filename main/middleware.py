from .models import SubRubric
from django.contrib import messages


def bboard_context_processor(request):
    context = {'rubrics': SubRubric.objects.all()}
    context['keyword'] = ''
    context['all'] = ''
    if 'keyword' in request.GET:
        keyword = request.GET['keyword']
        if keyword:
            context['keyword'] = '?keyword=' + keyword
            context['all'] = context['keyword']
    if 'page' in request.GET:
        page = request.GET['page']
        if page != '1':
            if context['all']:
                context['all'] += '&page=' + page
            else:
                context['all'] = '?page=' + page
    return context


class UserCategoryMiddleware:
    """
    Собственный посредник для предварительной
    обработки запросов и определения категории пользователя.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Определяем категорию пользователя
        if request.user.is_authenticated:
            if request.user.is_superuser:
                category = 'Администратор'
            elif request.user.is_staff:
                category = 'Сотрудник'
            else:
                category = 'Пользователь'
        else:
            category = 'Гость'

        # Сохраняем категорию в объекте запроса
        request.user_category = category

        # Уведомляем пользователя при изменении категории
        if request.session.get('category_notice_shown') != category:
            messages.info(
                request,
                f'Ваш запрос предварительно обработан. '
                f'Категория пользователя: {category}.'
            )

            request.session['category_notice_shown'] = category

        # Передаём запрос следующему обработчику
        response = self.get_response(request)

        return response
