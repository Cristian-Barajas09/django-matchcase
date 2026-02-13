"""django match case application"""
try:
    from django.apps import AppConfig
except ImportError as err:
    raise ImportError("django is required for use this app") from err

class DjangoMatchCaseConfig(AppConfig):
    """django match case app config"""
    name = 'django_matchcase'
    label = "matchcase"
