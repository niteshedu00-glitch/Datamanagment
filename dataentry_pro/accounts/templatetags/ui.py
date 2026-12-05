from django import template

register = template.Library()

@register.filter
def initials(user):
    name = (user.get_full_name() or user.get_username()).strip()
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper()

@register.filter
def role(user):
    if user.is_superuser:
        return "Administrator"
    if user.is_staff:
        return "Staff"
    return "Data entry"
