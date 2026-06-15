from professionals.models import Professional


def get_professional_for_user(user):
    if user.is_superuser:
        return None
    try:
        return user.professional
    except Professional.DoesNotExist:
        return None
