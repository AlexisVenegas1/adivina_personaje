from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from Principal import views as principal_views
from django.contrib.auth import views as auth_views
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
    path("surrender/", principal_views.rendicion, name="surrender"),
    path("dashboard/metrics/", admin_views.dashboard_metrics, name="dashboard_metrics"),
    path("api/metrics-data/", admin_views.api_metrics_data, name="api_metrics_data"),
    path("profile/", admin_views.profile_view, name="profile"),
    path("dashboard/users/", admin_views.manage_users, name="manage_users"),
    path("terms/", principal_views.terms_view, name="terms"),
    path("privacy/", principal_views.privacy_view, name="privacy"),
    path('reset_password/', auth_views.PasswordResetView.as_view(template_name="password_reset.html"), name='password_reset'),
    path('reset_password_sent/', auth_views.PasswordResetDoneView.as_view(template_name="password_reset_sent.html"), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name="password_reset_form.html"), name='password_reset_confirm'),
    path('reset_password_complete/', auth_views.PasswordResetCompleteView.as_view(template_name="password_reset_done_complete.html"), name='password_reset_complete'),
    path("get-hint/", principal_views.get_hint, name="get_hint"),
    path('pago/iniciar/', admin_views.iniciar_pago_vip, name='iniciar_pago_vip'),
    path('flow/retorno/', admin_views.retorno_flow, name='retorno_flow'),
    path('flow/confirmacion/', admin_views.confirmacion_flow, name='confirmacion_flow'),
    path("vip-info/", principal_views.vip_info_view, name="vip_info"),
    path('pago/exito/', admin_views.finish_payment, name='finish_payment'),
    path('dashboard/config/', admin_views.site_config_view, name='site_config'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)