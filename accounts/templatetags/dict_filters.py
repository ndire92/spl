from django import template

register = template.Library()

@register.filter
def dict_get(dict_obj, key):
    """Permet d'accéder à dict[key] dans un template."""
    return dict_obj.get(key, [])
