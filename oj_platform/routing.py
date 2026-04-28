from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(
        r'ws/contest/(?P<contest_id>\d+)/ranking/$',
        consumers.ContestRankingConsumer.as_asgi()
    ),
    re_path(
        r'ws/notifications/$',
        consumers.GlobalNotificationConsumer.as_asgi()
    ),
]
