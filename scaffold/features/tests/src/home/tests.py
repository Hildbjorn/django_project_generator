"""Тесты приложения home."""

from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    """Главная страница доступна анонимному пользователю."""

    def test_index_page_renders(self):
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="hero"')
