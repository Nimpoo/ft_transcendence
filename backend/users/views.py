from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET
from django.utils.decorators import method_decorator
from django.views import View
from django.db.models import Q
from django.conf import settings

import json
import re
import secrets
import jwt
import pyotp

from users.models import User
from users.serializers import UserSerializer
from utils.decorators import need_user
from users.consumers import all_consumers


class Index(View):

    def get(self, request: HttpRequest):
        users = User.objects.all().order_by("id")[:10]
        return JsonResponse(list([UserSerializer(user).data for user in users]), safe=False)

    def post(self, request: HttpRequest):  # Login with username only
        if len(request.body) == 0:
            return JsonResponse(
                {"error": "Bad Request", "message": "Missing body."}, status=400
            )

        try:
            body_payload = json.loads(request.body.decode("utf-8"))
        except json.JSONDecodeError:
            return JsonResponse(
                {"error": "Bad Request", "message": "Body must be JSON."}, status=400
            )

        login = body_payload.get("login", "").strip()

        if not login or len(login) < 2 or len(login) > 20:
            return JsonResponse(
                {"error": "Bad Request", "message": "Login must be 2-20 characters."},
                status=400,
            )

        if not re.match(r'^[a-zA-Z0-9_-]+$', login):
            return JsonResponse(
                {"error": "Bad Request", "message": "Login can only contain letters, numbers, _ and -."},
                status=400,
            )

        # Try to get existing user or create new one
        try:
            user = User.objects.get(login=login)
            # If user exists and is ephemeral, generate a unique username
            if user.is_ephemeral:
                suffix = secrets.token_hex(3)
                new_login = f"{login[:16]}_{suffix}"
                user = User.objects.create(
                    login=new_login,
                    display_name=new_login,
                    is_ephemeral=True
                )
            # If user exists and is NOT ephemeral (has 2FA), check 2FA
            elif user.dfa_secret:
                dfa = body_payload.get("dfa")
                if dfa is None:
                    return JsonResponse({"wait!": "yo I need dfa bro"})
                if not pyotp.TOTP(user.dfa_secret).verify(dfa):
                    return JsonResponse(
                        {"error": "dfa", "message": "Digits not correct."}, status=401
                    )
        except User.DoesNotExist:
            # Create new ephemeral user
            user = User.objects.create(
                login=login,
                display_name=login,
                is_ephemeral=True
            )

        return JsonResponse(
            {
                "access_token": jwt.encode(
                    {"id": user.id},
                    settings.JWT_SECRET,
                ),
                "login": user.login,  # Return actual login (may have suffix)
            }
        )


@require_GET
def get_user(request: HttpRequest) -> JsonResponse:
    query_id, query_login = request.GET.get("id"), request.GET.get("login")

    if query_id is not None:
        if query_login is not None:
            query = {"id": query_id, "login": query_login}
        else:
            query = {"id": query_id}
    elif query_login is not None:
        query = {"login": query_login}
    else:
        return JsonResponse(
            {"error": "Bad Request", "message": "Missing 'id' or 'login' fields."},
            status=400,
        )

    return JsonResponse(
        UserSerializer(
            get_object_or_404(User, **query),
        ).data
    )


@require_GET
@need_user
def search(request: HttpRequest, user: User) -> JsonResponse:
    query = request.GET.get("q")
    results = User.objects.filter(Q(login__icontains=query) | Q(display_name__icontains=query))
    return JsonResponse([UserSerializer(user).data for user in results], safe=False)


@require_GET
def get_online_users(request: HttpRequest):
    target_id = request.GET.get("user")

    if target_id is not None:
        
        try:
            id = int(target_id)
        except ValueError:
            return JsonResponse(
                {"error": "Bad Request", "message": "You must provide valid integer."}, status=400
            )

        try:
            target = User.objects.get(id=target_id)
        except User.DoesNotExist:
            return JsonResponse({"error": "Not Found", "message": "The provided id does not match a user."}, status=404)

        return JsonResponse({"online": target.id in [consumer.user.id for consumer in all_consumers]})

    return JsonResponse(
        [UserSerializer(consumer.user).data for consumer in all_consumers],
        safe=False,
    )


class Me(View):

    @method_decorator((need_user), name="dispatch")
    def get(self, request: HttpRequest, user: User):
        serializer = UserSerializer(user)
        return JsonResponse(serializer.data)

    @method_decorator((need_user), name="dispatch")
    def post(self, request: HttpRequest, user: User) -> JsonResponse:
        display_name = request.POST.get("display_name")

        if display_name:

            if not 4 <= len(display_name) <= 30:
                return JsonResponse(
                    {
                        "error": "Bad Request",
                        "message": "display name have to be between 4 and 30 characters.",
                    },
                    status=400,
                )
            if not re.match(r'^[ -~]+$', display_name):
                return JsonResponse(
                    {
                        "error": "Bad Request",
                        "message": "display name provided is invalid.",
                    },
                    status=400,
                )
            if not User.objects.filter(display_name=display_name).exists():
                user.display_name = display_name

        new_avatar = request.FILES.get("avatar")
        if new_avatar:
            user.avatar.delete()
            user.avatar.save(user.login + ".jpg", new_avatar)

        user.save()
        serializer = UserSerializer(user)

        return JsonResponse(serializer.data)


class DFA(View):

    @method_decorator((need_user), name="dispatch")
    def get(self, request: HttpRequest, user: User) -> JsonResponse:
        return JsonResponse({"dfa_secret": user.dfa_secret})

    @method_decorator((need_user), name="dispatch")
    def post(self, request: HttpRequest, user: User) -> JsonResponse:

        if user.dfa_secret is not None:
            return JsonResponse(
                {"error": "Forbidden", "message": "You have already enabled dfa."},
                status=403,
            )

        user.dfa_secret = pyotp.random_base32()
        user.save()

        return JsonResponse({"dfa_secret": user.dfa_secret})

    @method_decorator((need_user), name="dispatch")
    def delete(self, request: HttpRequest, user: User) -> JsonResponse:

        if user.dfa_secret is None:
            return JsonResponse(
                {"error": "Forbidden", "message": "You have already disabled dfa."},
                status=403,
            )

        user.dfa_secret = None
        user.save()

        return JsonResponse({"message": "dfa disabled"})
