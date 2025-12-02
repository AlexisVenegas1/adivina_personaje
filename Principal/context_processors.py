from .models import ConfiguracionWeb

def site_config(request):
    config, created = ConfiguracionWeb.objects.get_or_create(id=1)
    return {
        'GLOBAL_CONFIG': config
    }