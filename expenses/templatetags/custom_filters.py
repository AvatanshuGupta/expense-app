from django import template

register = template.Library()


@register.filter
def divide(value, arg):
    """Divide value by arg"""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0


@register.filter
def min_value(value, arg):
    """Return the minimum of value and arg"""
    try:
        return min(float(value), float(arg))
    except (ValueError, TypeError):
        return value


@register.filter
def to_json(value):
    """Serialize a value to JSON for use in JavaScript"""
    import json
    from django.core.serializers.json import DjangoJSONEncoder
    return json.dumps(value, cls=DjangoJSONEncoder)


@register.filter
def sum_budget_amounts(budget_data):
    """Sum budget amounts from budget_data list"""
    try:
        return sum(float(item['budget'].amount) for item in budget_data)
    except (KeyError, TypeError, ValueError, AttributeError):
        return 0