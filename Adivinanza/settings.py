from pathlib import Path
import os

# ==========================================
# CONFIGURACIÓN BASE DEL PROYECTO
# ==========================================

# Rutas base del sistema para localizar archivos
BASE_DIR = Path(__file__).resolve().parent.parent

# Seguridad (Llave secreta y Modo Debug)
# NOTA: En producción, DEBUG debe ser False y SECRET_KEY debe leerse de variables de entorno.
SECRET_KEY = 'django-insecure-mjqcmj#-rj+n^8d_rk=zunx@nv7+i%@m#&#rwhg)!p9-6#@8f2'
DEBUG = True

# Hosts permitidos para desarrollo local
ALLOWED_HOSTS = ['localhost', '127.0.0.1']


# ==========================================
# APLICACIONES Y MIDDLEWARE
# ==========================================

INSTALLED_APPS = [
    # Apps nativas de Django
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Apps del Proyecto
    'Principal',      # Núcleo del juego y modelos
    'Administracion', # Panel de gestión y lógica de negocio
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'Adivinanza.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')], # Carpeta global de templates
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Context Processor propio para Configuración Global (Logo, Títulos)
                'Principal.context_processors.site_config',
            ],
        },
    },
]

WSGI_APPLICATION = 'Adivinanza.wsgi.application'


# ==========================================
# BASE DE DATOS
# ==========================================

# Conexión a MySQL (XAMPP)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'adivinanza_db',
        'USER': 'user_adivinanza',
        'PASSWORD': 'Holitas01',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'init_command': 'SET sql_mode="STRICT_ALL_TABLES"',
        },
    },
}

# Tipo de campo para IDs (Claves primarias)
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ==========================================
# INTERNACIONALIZACIÓN
# ==========================================

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True


# ==========================================
# ARCHIVOS ESTÁTICOS Y MULTIMEDIA
# ==========================================

# CSS, JS e Imágenes del sistema
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]

# Archivos subidos por el usuario (Avatares, Personajes)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ==========================================
# VALIDACIÓN DE CONTRASEÑAS
# ==========================================

AUTH_PASSWORD_VALIDATORS = [
    { 'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator', },
    { 'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', },
    { 'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator', },
    { 'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator', },
]


# ==========================================
# INTEGRACIONES EXTERNAS
# ==========================================

# 1. Configuración de Correo (SMTP Gmail)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'vegeta89973@gmail.com'  
EMAIL_HOST_PASSWORD = 'kahk taem vlmc nehn'        
DEFAULT_FROM_EMAIL = 'Web de Adivinanzas <vegeta89973@gmail.com>'

# 2. Pasarela de Pago (Flow Sandbox)
FLOW_API_KEY = '3CDF4C8E-16EC-446A-813B-31EL6CDB2520' 
FLOW_SECRET_KEY = 'c979437f868f9abf814111167e2ce5584a54c60f'
FLOW_URL = 'https://sandbox.flow.cl/api' 
FLOW_COMMERCE_EMAIL = 'alexis.venegas89973@gmail.com'