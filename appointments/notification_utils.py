from django.conf import settings
from django.contrib.auth.models import Group, User
from django.db.models import Q

from appointments.models import Notification, NotificationRead


def _get_target_group():
    group_name = getattr(settings, "NOTIFICATION_GROUP", "gerencia")
    return Group.objects.filter(name=group_name).first()


def create_notification(message: str, link: str = "", group_name: str | None = None) -> Notification:
    if group_name:
        group = Group.objects.filter(name=group_name).first()
    else:
        group = _get_target_group()
    return Notification.objects.create(group=group, message=message, link=link)


def get_notifications_for_user(user: User):
    groups = user.groups.all()
    return Notification.objects.filter(
        Q(group__isnull=True) | Q(group__in=groups)
    ).exclude(
        reads__user=user
    ).order_by("-created_at")


def get_unread_count(user: User) -> int:
    return get_notifications_for_user(user).count()


def mark_as_read(notification_id: int, user: User):
    NotificationRead.objects.get_or_create(
        notification_id=notification_id, user=user
    )
