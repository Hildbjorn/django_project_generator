"""
Маршруты проекта __PROJECT_NAME__.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import get_messages

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('home.urls')),
    # feature:auth_custom
    path('account/', include('users.urls')),
    # /feature:auth_custom
    # feature:auth_standard
    path('account/', include('accounts.urls')),
    # /feature:auth_standard
    # feature:api
    path('api/', include('api.urls')),
    # /feature:api
    path('captcha/', include('captcha.urls')),
    path('get-messages/', get_messages, name='get_messages'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = '__PROJECT_NAME__.views.page_not_found_view'
