
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, Http404
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.views.generic.edit import UpdateView, CreateView, DeleteView
from django.views.generic.base import TemplateView
from django.urls import reverse_lazy
from django.core.signing import BadSignature
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q

from .models import AdvUser, Bb, SubRubric, Comment
from .forms import (
    ProfileEditForm, RegisterForm, SearchForm, BbForm,
    AIFormSet, UserCommentForm, GuestCommentForm
)
from .utilities import signer


def start(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('main:admin_dashboard')
        return redirect('main:index')
    return render(request, 'main/start.html')


def index(request):
    bbs = Bb.objects.filter(is_active=True).select_related('rubric')[:10]
    context = {'bbs': bbs}
    return render(request, 'main/index.html', context)


def other_page(request, page):
    try:
        template = get_template('main/' + page + '.html')
    except TemplateDoesNotExist:
        raise Http404
    return HttpResponse(template.render(request=request))


class BBLoginView(LoginView):
    template_name = 'main/login.html'

    def form_valid(self, form):
        role = self.request.POST.get('role', 'user')
        user = form.get_user()

        if role == 'admin' and not user.is_staff:
            form.add_error(
                None,
                'У этой учётной записи нет прав администратора.'
            )
            return self.form_invalid(form)

        response = super().form_valid(form)

        if role == 'admin':
            return redirect('main:admin_dashboard')

        return redirect('main:index')


@login_required
def profile(request):
    bbs = Bb.objects.filter(author=request.user.pk)
    context = {'bbs': bbs}
    return render(request, 'main/profile.html', context)


class BBLogoutView(LogoutView):
    pass


class ProfileEditView(SuccessMessageMixin, LoginRequiredMixin, UpdateView):
    model = AdvUser
    template_name = 'main/profile_edit.html'
    form_class = ProfileEditForm
    success_url = reverse_lazy('main:profile')
    success_message = 'Данные пользователя изменены'

    def setup(self, request, *args, **kwargs):
        self.user_id = request.user.pk
        return super().setup(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if not queryset:
            queryset = self.get_queryset()
        return get_object_or_404(queryset, pk=self.user_id)


class PasswordEditView(SuccessMessageMixin, LoginRequiredMixin, PasswordChangeView):
    template_name = 'main/password_edit.html'
    success_url = reverse_lazy('main:profile')
    success_message = 'Пароль пользователя изменен'


class RegisterView(CreateView):
    model = AdvUser
    template_name = 'main/register.html'
    form_class = RegisterForm
    success_url = reverse_lazy('main:register_done')


class RegisterDoneView(TemplateView):
    template_name = 'main/register_done.html'


def user_activate(request, sign):
    try:
        username = signer.unsign(sign)
    except BadSignature:
        return render(request, 'main/activation_failed.html')

    user = get_object_or_404(AdvUser, username=username)
    template = (
        'main/activation_done_earlier.html'
        if user.is_activated else 'main/activation_done.html'
    )
    user.is_active = True
    user.is_activated = True
    user.save()
    return render(request, template)


class ProfileDeleteView(SuccessMessageMixin, LoginRequiredMixin, DeleteView):
    model = AdvUser
    template_name = 'main/profile_delete.html'
    success_url = reverse_lazy('main:start')
    success_message = 'Пользователь удален'

    def setup(self, request, *args, **kwargs):
        self.user_id = request.user.pk
        return super().setup(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        logout(request)
        return super().post(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if not queryset:
            queryset = self.get_queryset()
        return get_object_or_404(queryset, pk=self.user_id)


def rubric_bbs(request, pk):
    rubric = get_object_or_404(SubRubric, pk=pk)
    bbs = Bb.objects.filter(is_active=True, rubric=pk)

    if 'keyword' in request.GET:
        keyword = request.GET['keyword']
        q = Q(title__icontains=keyword) | Q(content__icontains=keyword)
        bbs = bbs.filter(q)
    else:
        keyword = ''

    form = SearchForm(initial={'keyword': keyword})
    paginator = Paginator(bbs, 2)
    page_num = request.GET.get('page', 1)
    page = paginator.get_page(page_num)

    context = {
        'rubric': rubric,
        'page': page,
        'bbs': page.object_list,
        'form': form
    }
    return render(request, 'main/rubric_bbs.html', context)


def bb_detail(request, rubric_pk, pk):
    bb = get_object_or_404(Bb, pk=pk)
    initial = {'bb': bb.pk}

    if request.user.is_authenticated:
        initial['author'] = request.user.username
        form_class = UserCommentForm
    else:
        form_class = GuestCommentForm

    form = form_class(initial=initial)

    if request.method == 'POST':
        c_form = form_class(request.POST)
        if c_form.is_valid():
            c_form.save()
            messages.add_message(
                request, messages.SUCCESS, 'Комментарий добавлен'
            )
            return redirect(request.get_full_path_info())
        else:
            form = c_form
            messages.add_message(
                request, messages.WARNING, 'Комментарий не добавлен'
            )

    ais = bb.additionalimage_set.all()
    comments = Comment.objects.filter(bb=pk, is_active=True)
    context = {'bb': bb, 'ais': ais, 'comments': comments, 'form': form}
    return render(request, 'main/bb_detail.html', context)


@login_required
def profile_bb_add(request):
    if request.method == 'POST':
        form = BbForm(request.POST, request.FILES)

        if form.is_valid():
            bb = form.save(commit=False)
            bb.author = request.user
            formset = AIFormSet(request.POST, request.FILES, instance=bb)

            if formset.is_valid():
                with transaction.atomic():
                    bb.save()
                    formset.save()

                messages.add_message(
                    request, messages.SUCCESS, 'Объявление добавлено'
                )
                return redirect('main:profile')
        else:
            formset = AIFormSet(request.POST, request.FILES)
    else:
        form = BbForm(initial={'author': request.user.pk})
        formset = AIFormSet()

    context = {'form': form, 'formset': formset}
    return render(request, 'main/profile_bb_add.html', context)


@login_required
def profile_bb_detail(request, pk):
    bb = get_object_or_404(Bb, pk=pk)
    ais = bb.additionalimage_set.all()
    comments = Comment.objects.filter(bb=pk, is_active=True)
    context = {'bb': bb, 'ais': ais, 'comments': comments}
    return render(request, 'main/profile_bb_detail.html', context)


@login_required
def profile_bb_edit(request, pk):
    bb = get_object_or_404(Bb, pk=pk, author=request.user)

    if request.method == 'POST':
        form = BbForm(request.POST, request.FILES, instance=bb)
        formset = AIFormSet(request.POST, request.FILES, instance=bb)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                bb = form.save()
                formset.instance = bb
                formset.save()

            messages.add_message(
                request, messages.SUCCESS, 'Объявление исправлено'
            )
            return redirect('main:profile')
    else:
        form = BbForm(instance=bb)
        formset = AIFormSet(instance=bb)

    context = {'form': form, 'formset': formset}
    return render(request, 'main/profile_bb_edit.html', context)


@login_required
def profile_bb_delete(request, pk):
    bb = get_object_or_404(Bb, pk=pk, author=request.user)

    if request.method == 'POST':
        with transaction.atomic():
            bb.delete()

        messages.add_message(
            request,
            messages.SUCCESS,
            'Объявление и связанные изображения успешно удалены'
        )
        return redirect('main:profile')

    context = {'bb': bb}
    return render(request, 'main/profile_bb_delete.html', context)


def is_site_admin(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(is_site_admin)
def admin_dashboard(request):
    bbs = Bb.objects.select_related('author', 'rubric').order_by('-created_at')
    context = {'bbs': bbs}
    return render(request, 'main/admin_dashboard.html', context)


@user_passes_test(is_site_admin)
def admin_bb_edit(request, pk):
    bb = get_object_or_404(Bb, pk=pk)

    if request.method == 'POST':
        form = BbForm(request.POST, request.FILES, instance=bb)
        formset = AIFormSet(request.POST, request.FILES, instance=bb)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                bb = form.save()
                formset.instance = bb
                formset.save()

            messages.success(request, 'Объявление успешно изменено')
            return redirect('main:admin_dashboard')
    else:
        form = BbForm(instance=bb)
        formset = AIFormSet(instance=bb)

    return render(request, 'main/admin_bb_edit.html', {
        'form': form,
        'formset': formset,
        'bb': bb,
    })


@user_passes_test(is_site_admin)
def admin_bb_delete(request, pk):
    bb = get_object_or_404(Bb, pk=pk)

    if request.method == 'POST':
        with transaction.atomic():
            bb.delete()

        messages.success(
            request,
            'Объявление и связанные изображения успешно удалены'
        )
        return redirect('main:admin_dashboard')

    return render(request, 'main/admin_bb_delete.html', {'bb': bb})
