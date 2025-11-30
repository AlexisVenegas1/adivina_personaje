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
    path("register/", admin_views.user_register, name="register"),
    path("login/", admin_views.user_login, name="login"),
    path("logout/", admin_views.user_logout, name="logout"),
    path("dashboard/", admin_views.dashboard_admin, name="dashboard_admin"),
    path("crud_ver_db/", admin_views.crud_db, name="crud_ver_db"),
    path("agregar_personaje_db/", admin_views.agregar_personaje_db, name="agregar_personaje_db"),
    path("editar_personaje_db/<int:id>/", admin_views.editar_personaje_db, name="editar_personaje_db"),
    path("eliminar_personaje_db/<int:id>/", admin_views.eliminar_personaje_db, name="eliminar_personaje_db"),

]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)