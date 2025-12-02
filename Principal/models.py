from django.db import models
from django.core.validators import FileExtensionValidator
from django.contrib.auth.models import User

# === 1. MODELO DE PERSONAJES (DB) ===
class Personajes_db(models.Model):
    nombre = models.CharField("Nombre", max_length=100)
    genero = models.CharField("Género", max_length=10)
    especie = models.CharField("Especie", max_length=50)
    origen = models.CharField("Origen", max_length=100)
    afiliacion = models.CharField("Afiliación", max_length=100)
    primera_aparicion = models.CharField("Primera Aparición", max_length=100, default="Desconocido")
    color_pelo = models.CharField("Color de Pelo", max_length=50, default="Desconocido")
    imagen = models.ImageField(
        upload_to='personajes/',
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'gif'])],
        blank=True,
        null=True
    )

    class Meta:
        db_table = "Personajes_db"
        verbose_name = "Personaje"
        verbose_name_plural = "Personajes"

    def __str__(self):
        return self.nombre


# === 2. MODELO DE USUARIOS PERSONALIZADOS ===
class Usuarios(models.Model):
    usuario = models.CharField("Usuario", max_length=50, unique=True)
    correo = models.EmailField("Correo", max_length=100, unique=True)
    contrasena = models.CharField("Contraseña", max_length=128)    
    rol = models.CharField(
        "Rol",
        max_length=10,
        choices=[
            ("VIP", "VIP"),
            ("NORMAL", "Normal"),
            ("ADMIN", "Administrador"),
        ],
        default="NORMAL",
    )

    activo = models.BooleanField(default=True)
    avatar = models.CharField(max_length=50, default="avatars/1.png")

    creado = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        db_table = "Usuarios"
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return self.usuario


# === 3. MODELO DE PARTIDAS ===
class Partida(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    personaje = models.ForeignKey(Personajes_db, on_delete=models.SET_NULL, null=True)
    intentos = models.IntegerField(default=0)
    ganada = models.BooleanField(default=False)
    tiempo_segundos = models.IntegerField(default=0)
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.usuario.username} - {self.intentos} intentos"


# === 4. MODELO DE DETALLE DE INTENTOS ===
class IntentoDetalle(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name='detalles')
    personaje_intento = models.ForeignKey(Personajes_db, on_delete=models.CASCADE)
    es_correcto = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

# ... tus otros modelos ...

# === 5. CONFIGURACIÓN GLOBAL DEL SITIO (SINGLETON) ===
class ConfiguracionWeb(models.Model):
    # Datos básicos
    titulo_web = models.CharField("Título del Sitio", max_length=50, default="Web de Adivinanzas")
    mensaje_bienvenida = models.CharField("Subtítulo Hero", max_length=200, default="Bienvenido a la mejor plataforma de trivia")
    email_contacto = models.EmailField("Email de Contacto", default="admin@adivinanzas.cl")
    
    # Branding
    logo = models.ImageField("Logo del Sitio", upload_to="branding/", blank=True, null=True)
    
    # Opciones extra
    modo_mantenimiento = models.BooleanField("Modo Mantenimiento", default=False)
    
    class Meta:
        verbose_name = "Configuración del Sitio"
        verbose_name_plural = "Configuración del Sitio"

    def __str__(self):
        return "Configuración Principal"

    def save(self, *args, **kwargs):
        # Esto asegura que solo exista 1 fila en la tabla (Singleton)
        if not self.pk and ConfiguracionWeb.objects.exists():
            # Si intentas crear otra, actualiza la primera en su lugar
            return ConfiguracionWeb.objects.first().save(*args, **kwargs)
        return super(ConfiguracionWeb, self).save(*args, **kwargs)