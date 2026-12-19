"""
Общие представления проекта __PROJECT_NAME__.
"""

from django.conf import settings
from django.shortcuts import render

__all__ = ('index',)


def index(request):
    """Стартовая страница-заглушка."""
    return render(
        request,
        'home.html',
        {
            'project_name': __name__.split('.')[0],
            'site_name': settings.SITE_NAME,
        },
    )
