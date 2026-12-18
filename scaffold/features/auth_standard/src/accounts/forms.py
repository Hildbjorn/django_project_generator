"""Формы стандартного приложения аккаунтов."""

from captcha.fields import CaptchaField, CaptchaTextInput
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


class LoginForm(AuthenticationForm):
    """Форма входа на стандартной модели User."""

    username = forms.CharField(
        label='Имя пользователя',
        widget=forms.TextInput(
            attrs={
                'autofocus': True,
                'class': 'form-control floating',
                'placeholder': 'username',
                'autocomplete': 'username',
            }
        ),
    )


class SignUpForm(UserCreationForm):
    """Регистрация со стандартной моделью User."""

    email = forms.EmailField(
        label='E-mail',
        required=True,
        widget=forms.EmailInput(
            attrs={
                'class': 'form-control floating',
                'placeholder': 'name@example.com',
                'autocomplete': 'email',
            }
        ),
    )

    captcha = CaptchaField(
        widget=CaptchaTextInput(
            attrs={
                'class': 'd-flex flex-row form-control',
                'placeholder': 'Введите решение уравнения',
            }
        )
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('username', 'first_name', 'last_name'):
            field = self.fields.get(name)
            if field:
                field.widget.attrs.setdefault(
                    'class', 'form-control floating'
                )

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Пользователь с таким e-mail уже есть.')
        return email


class ProfileForm(forms.ModelForm):
    """Редактирование базовых полей профиля."""

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control floating')
