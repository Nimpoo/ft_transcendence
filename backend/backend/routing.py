from django.urls import path

from users.consumers import UserConsumer
from game.consumers import GameConsumer


websocket_urlpatterns = [
    path("api/users/", UserConsumer.as_asgi()),
    path('api/game/', GameConsumer.as_asgi()),
]
