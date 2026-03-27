from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Permite acceder a un valor de diccionario por clave en la plantilla."""
    if dictionary is None:
        return 0
    return dictionary.get(key, 0) 

@register.filter
def combine_strings(value, arg):
    """Filtro para concatenar dos cadenas (Ej: 'M_'|combine_strings:grupo)"""
    return str(value) + str(arg)