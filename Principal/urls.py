from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from Principal import views as principal_views
from Administracion import views as admin_views

urlpatterns = [
    path('', principal_views.index, name='index'),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)