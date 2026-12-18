"""Маршруты стандартного приложения аккаунтов."""

from django.urls import path

from .views import (
    CustomLoginView,
    CustomLogoutView,
    LoginModalView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
    ProfileUpdateView,
    SignupModalView,
    SignUpView,
)

urlpatterns = [
    # Регистрация
    path('signup/', SignUpView.as_view(), name='profile_signup'),
    path('signup-modal/', SignupModalView.as_view(), name='profile_signup_modal'),
    # Вход и выход
    path('login/', CustomLoginView.as_view(), name='profile_login'),
    path('login-modal/', LoginModalView.as_view(), name='profile_login_modal'),
    path('logout/', CustomLogoutView.as_view(), name='profile_logout'),
    # Восстановление пароля
    path('password-reset/', PasswordResetView.as_view(), name='password_reset'),
    path(
        'password-reset/done/',
        PasswordResetDoneView.as_view(
            template_name='registration/password_reset_done.html'
        ),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        PasswordResetConfirmView.as_view(
            template_name='registration/password_reset_confirm.html'
        ),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        PasswordResetCompleteView.as_view(
            template_name='registration/password_reset_complete.html'
        ),
        name='password_reset_complete',
    ),
    # Профиль
    path('profile/', ProfileUpdateView.as_view(), name='profile'),
]
