from django.db import models
from django.core.validators import FileExtensionValidator

# Modelo para almacenar personajes 
class Personajes_db(models.Model):
	nombre = models.CharField("Nombre", max_length=100)
	genero = models.CharField("Género",max_length=10)
	especie = models.CharField("Especie", max_length=50)
	origen = models.CharField("Origen", max_length=100)
	afiliacion = models.CharField("Afiliación", max_length=100)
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


# Modelo simple para usuarios
class Usuarios(models.Model):
	usuario = models.CharField("Usuario", max_length=50, unique=True)
	correo = models.EmailField("Correo", max_length=100, unique=True)
	contrasena = models.CharField("Contraseña", max_length=20)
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
	creado = models.DateTimeField("Creado", auto_now_add=True)

	class Meta:
		db_table = "Usuarios"
		verbose_name = "Usuario"
		verbose_name_plural = "Usuarios"

	def __str__(self):
		return self.usuario

