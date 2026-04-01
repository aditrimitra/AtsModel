from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Allows dict lookup by variable key in templates: {{ dict|get_item:key }}"""
    if isinstance(dictionary, dict):
        return dictionary.get(str(key), '')
    return ''
