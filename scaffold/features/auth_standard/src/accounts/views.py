"""Представления стандартного приложения аккаунтов."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import FormView, UpdateView

from .forms import LoginForm, ProfileForm, SignUpForm

__all__ = (
    'CustomLoginView',
    'CustomLogoutView',
    'PasswordResetCompleteView',
    'PasswordResetConfirmView',
    'PasswordResetDoneView',
    'PasswordResetView',
    'ProfileUpdateView',
    'SignUpView',
    'SignupModalView',
    'LoginModalView',
)

LOGIN_TEMPLATE = 'registration/login.html'
SIGNUP_TEMPLATE = 'registration/signup.html'


class SignUpView(SuccessMessageMixin, FormView):
    """Регистрация пользователя на стандартной модели User."""

    form_class = SignUpForm
    template_name = SIGNUP_TEMPLATE
    success_url = reverse_lazy('index')
    success_message = 'Регистрация прошла успешно. Теперь можно войти.'

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)


class SignupModalView(View):
    """Регистрация во всплывающем окне."""

    template_name = 'accounts/components/signup_modal.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {'form': SignUpForm()})

    def post(self, request, *args, **kwargs):
        form = SignUpForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {'form': form})
        user = form.save()
        login(request, user)
        messages.success(request, 'Регистрация прошла успешно.')
        response = render(request, self.template_name, {'form': SignUpForm()})
        response['HX-Redirect'] = reverse('profile')
        return response


class CustomLoginView(LoginView):
    """Вход на сайт."""

    form_class = LoginForm
    template_name = LOGIN_TEMPLATE
    redirect_authenticated_user = True


class LoginModalView(View):
    """Вход во всплывающем окне."""

    template_name = 'accounts/components/login_modal.html'

    def get(self, request, *args, **kwargs):
        return render(
            request,
            self.template_name,
            {'form': LoginForm(request=request)},
        )

    def post(self, request, *args, **kwargs):
        form = LoginForm(request=request, data=request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {'form': form})
        login(request, form.get_user())
        response = render(request, self.template_name, {'form': form})
        response['HX-Redirect'] = reverse('profile')
        return response


class CustomLogoutView(LogoutView):
    """Выход из аккаунта."""

    next_page = reverse_lazy('index')


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Редактирование собственного профиля."""

    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('profile')
    success_message = 'Данные успешно обновлены.'

    def get_object(self, queryset=None):
        return self.request.user
