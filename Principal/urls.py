from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from Principal import views as principal_views
from Administracion import views as admin_views

urlpatterns = [
    path('', principal_views.index, name='index'),
    path("dragon_ball/", principal_views.dragon_ball, name="dragon_ball"),
    path("check-guess/", principal_views.check_guess, name="check_guess"),
    path("nuevo/", principal_views.nuevo_personaje, name="nuevo_personaje"),
    path("buscar/", principal_views.buscar_nombres, name="buscar_nombres"),

]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)