from rest_framework.decorators import throttle_classes
from rest_framework.throttling import AnonRateThrottle
from django.contrib.auth import authenticate
from .cache import statistics
from django.core.mail import send_mail
from django.core import signing
from django.core.exceptions import ObjectDoesNotExist, ValidationError as Invalid
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.conf import settings
from django.db import transaction, IntegrityError
from django.utils.timezone import now, localdate
from rest_framework.decorators import (
    api_view,
    permission_classes,
    authentication_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import serializers as s
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from .models import User, Need, Donor, Notice, Match, Report
from .services import screen, record, change, schedule, ACTIVE
from .tasks import scan


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request, action):
    if action == "ready":
        User.objects.exists()
    return Response({"ok": True})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@csrf_protect
def auth(request, action):
    data = request.data
    email = (
        s.EmailField(max_length=150)
        .run_validation(data.get("email", "unknown@example.invalid"))
        .lower()
    )
    password = data.get("password", "")
    cookie = request.COOKIES.get("refresh", "")
    error = Response({"detail": "Check credentials or verification code"}, 400)
    try:
        if action == "logout":
            result = Response({})
            result.delete_cookie("refresh", path="/api/v1/auth/")
            if cookie:
                try:
                    RefreshToken(cookie).blacklist()
                except TokenError:
                    pass
            return result
        if action in ["register", "forgot-password"]:
            if not data.get("email"):
                return error
            user = User.objects.filter(username=email).first()
            if not user or (not user.is_active and not user.last_login):
                if (
                    action == "register"
                    and not user
                    and not User.objects.filter(email=email).exists()
                ):
                    user = User.objects.create_user(email, email, None, is_active=False)
            if user and (
                (action == "register" and not user.has_usable_password())
                or (action == "forgot-password" and user.is_active)
            ):
                code = signing.dumps([user.pk, user.password[-12:]], salt=action)
                send_mail("BloodBridge account code", code, None, [email])
            return Response({"detail": "Check your email for a code."})
        if action in ["verify-email", "reset-password"]:
            if not isinstance(password, str) or len(password) < 12:
                raise s.ValidationError("Use 12 or more characters")
            pk, stamp = signing.loads(
                data.get("code", ""),
                salt="register" if action == "verify-email" else "forgot-password",
                max_age=1800,
            )
            with transaction.atomic():
                u = User.objects.select_for_update().get(pk=pk, username=email)
                if stamp != u.password[-12:] or (
                    action == "reset-password" and not u.is_active
                ):
                    return error
                u.is_active = True
                u.set_password(password)
                u.save()
            return Response({})
        if action == "login":
            u = authenticate(username=email, password=password)
            if not u:
                return error
            token = RefreshToken.for_user(u)
            tokens = dict(access=str(token.access_token), refresh=str(token))
        elif action == "refresh" and cookie:
            tokens = TokenRefreshSerializer().validate({"refresh": cookie})
        else:
            return error
        result = Response({"access": tokens["access"]})
        result.set_cookie(
            "refresh",
            tokens["refresh"],
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Strict",
            path="/api/v1/auth/",
            max_age=86400,
        )
        return result
    except (TokenError, signing.BadSignature, ObjectDoesNotExist, IntegrityError):
        return error


class Geo(s.ModelSerializer):
    lat = s.FloatField(min_value=-90, max_value=90)
    lon = s.FloatField(min_value=-180, max_value=180)


class Profile(Geo):
    radius = s.IntegerField(min_value=1, max_value=50)

    class Meta:
        model = Donor
        exclude = ["user", "deferred"]

    def validate(self, data):
        if any(data.get(k) and data[k] > localdate() for k in ["birth", "last"]):
            raise s.ValidationError("Future date")
        return data


class Case(Geo):
    units = s.IntegerField(min_value=1, max_value=100)

    class Meta:
        model = Need
        exclude = ["owner", "next_scan", "step"]
        read_only_fields = ["status"]

    def validate_due(self, value):
        if value <= now():
            raise s.ValidationError("Choose a future time")
        return value


@api_view(["POST", "PATCH"])
def profile(request):
    form = Profile(
        Donor.objects.filter(user=request.user).first(),
        data=request.data,
        partial=request.method == "PATCH" and hasattr(request.user, "donor"),
    )
    form.is_valid(raise_exception=True)
    return Response(screen(form.save(user=request.user)))


@api_view(["GET", "POST"])
def requests(request):
    if request.method == "GET":
        return Response(Case(Need.objects.filter(owner=request.user), many=True).data)
    form = Case(data=request.data)
    form.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            n = form.save(owner=request.user)
            record(n, request.user, "Created")
            schedule(n)
    except IntegrityError:
        raise s.ValidationError("Duplicate request")
    return Response(form.data, 201)


@api_view(["POST"])
def act(request, pk, action):
    try:
        if action == "report":
            Report.objects.create(
                user=request.user,
                need=Need.objects.get(pk=pk),
                reason=s.CharField(max_length=200).run_validation(
                    request.data.get("reason")
                ),
            )
            return Response({})
        if action not in ["respond", "withdraw", "cancel", "confirm-donation"]:
            return Response(status=404)
        return Response(
            {"status": change(pk, request.user, action, request.data).status}
        )
    except (ObjectDoesNotExist, ValueError, IntegrityError, Invalid):
        return Response({"detail": "Action unavailable"}, 409)


@api_view(["POST"])
def read(request):
    Notice.objects.filter(user=request.user).update(read=True)
    return Response({})


@api_view(["GET"])
def dashboard(request):
    if settings.CELERY_TASK_ALWAYS_EAGER:
        scan()
    u = request.user
    d = Donor.objects.filter(user=u).first()
    owned = (
        Need.objects.filter(owner=u)
        .prefetch_related("match_set", "event_set")
        .order_by("-created")[:50]
    )
    return Response(
        dict(
            email=u.email,
            organization=u.organization,
            approved=u.approved,
            profile=Profile(d).data if d else None,
            eligibility=screen(d) if d else None,
            notices=Notice.objects.filter(user=u)
            .order_by("-id")
            .values("message", "read", "created")[:50],
            requests=[
                dict(
                    Case(n).data,
                    responses=[
                        dict(id=m.id, status=m.status) for m in n.match_set.all()
                    ],
                    timeline=[e.action for e in n.event_set.all()],
                )
                for n in owned
            ],
            matches=[
                dict(
                    id=m.need_id,
                    hospital=m.need.hospital,
                    group=m.need.group,
                    component=m.need.component,
                    urgency=m.need.urgency,
                    due=m.need.due,
                    status=m.status,
                    distance=m.distance,
                    confirmed=m.confirmed,
                )
                for m in Match.objects.filter(donor__user=u)
                .select_related("need")
                .order_by("-id")[:100]
            ],
        )
    )


class PublicReadThrottle(AnonRateThrottle):
    scope = "summaries"
    rate = "120/min"


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([PublicReadThrottle])
@ensure_csrf_cookie
def public(request):
    qs = Need.objects.filter(status__in=ACTIVE, due__gt=now())
    stats = statistics(
        lambda: dict(
            donors=Donor.objects.filter(
                available=True, consent=True, user__is_active=True
            ).count(),
            requests=qs.count(),
            confirmed=Match.objects.filter(status="Confirmed").count(),
        )
    )
    return Response(
        dict(
            stats=stats,
            cases=qs.order_by("due").values(
                "group", "city", "units", "component", "urgency", "due"
            )[:30],
        )
    )
