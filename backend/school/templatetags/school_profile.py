from django import template

from ..models import SchoolProfile

register = template.Library()


@register.simple_tag
def school_profile():
    return SchoolProfile.load()
