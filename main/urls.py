
from django.urls import path
from .views import (
    start, index, other_page, BBLoginView, profile,
    BBLogoutView, ProfileEditView, PasswordEditView,
    RegisterView, RegisterDoneView, user_activate,
    ProfileDeleteView, rubric_bbs, bb_detail,
    profile_bb_add, profile_bb_detail,
    profile_bb_edit, profile_bb_delete,
    admin_dashboard, admin_bb_edit, admin_bb_delete
)

app_name = 'main'

urlpatterns = [
    path('', start, name='start'),
    path('catalog/', index, name='index'),

    path('accounts/login/', BBLoginView.as_view(), name='login'),
    path('accounts/logout/', BBLogoutView.as_view(), name='logout'),
    path('accounts/password/edit/', PasswordEditView.as_view(), name='password_edit'),
    path('accounts/profile/edit/', ProfileEditView.as_view(), name='profile_edit'),
    path('accounts/profile/delete/', ProfileDeleteView.as_view(), name='profile_delete'),
    path('accounts/profile/add/', profile_bb_add, name='profile_bb_add'),
    path('accounts/profile/edit/<int:pk>/', profile_bb_edit, name='profile_bb_edit'),
    path('accounts/profile/delete/<int:pk>/', profile_bb_delete, name='profile_bb_delete'),
    path('accounts/profile/<int:pk>/', profile_bb_detail, name='profile_bb_detail'),
    path('accounts/profile/', profile, name='profile'),

    path('admin-panel/', admin_dashboard, name='admin_dashboard'),
    path('admin-panel/edit/<int:pk>/', admin_bb_edit, name='admin_bb_edit'),
    path('admin-panel/delete/<int:pk>/', admin_bb_delete, name='admin_bb_delete'),

    path('accounts/register/done/', RegisterDoneView.as_view(), name='register_done'),
    path('accounts/register/', RegisterView.as_view(), name='register'),
    path('accounts/activate/<str:sign>/', user_activate, name='activate'),

    path('<int:rubric_pk>/<int:pk>/', bb_detail, name='bb_detail'),
    path('<int:pk>/', rubric_bbs, name='rubric_bbs'),
    path('<str:page>/', other_page, name='other'),
]
