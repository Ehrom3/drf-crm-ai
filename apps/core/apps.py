from django.apps import AppConfig
from django.utils.module_loading import import_module


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = 'Общее'

    def ready(self):
        import_module('apps.core.schema')
