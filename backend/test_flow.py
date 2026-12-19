import pytest
from datetime import timedelta, date
from django.utils.timezone import now, localdate
from rest_framework.test import APIClient
from bridge.models import User, Donor, Need, Match, Notice, Rule
from bridge.services import screen
from bridge.tasks import search

pytestmark = pytest.mark.django_db(transaction=True)


def person(i):
    return User.objects.create_user(
        f"{i}@example.invalid", f"{i}@example.invalid", "fictional password"
    )


geo = dict(group="A+", lat=17.4, lon=78.5, city="Hyderabad", state="Telangana")


def donor(u):
    return Donor.objects.create(
        **geo,
        user=u,
        birth=date(1995, 1, 1),
        consent=True,
        name="Demo",
        postal="500001",
    )


@pytest.mark.parametrize("days,expected", [(89, False), (90, True), (91, True)])
def test_interval(days, expected):
    d = donor(person(1))
    Rule.objects.create(days=90)
    d.last = localdate() - timedelta(days=days)
    assert screen(d)["eligible"] == expected


@pytest.mark.parametrize("withdraw", [True, False])
def test_flow(withdraw, settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    owner, u = person(1), person(2)
    d = donor(u)
    far = donor(person(3))
    far.lat = 22
    far.save()
    c = APIClient()
    c.force_authenticate(owner)
    result = c.post(
        "/api/v1/requests/",
        dict(
            **geo,
            hospital="Demo",
            reference="Demo",
            urgency="Critical",
            due=(now() + timedelta(days=1)).isoformat(),
            units=1,
            component="Whole blood",
        ),
        format="json",
    )
    assert result.status_code == 201, result.data
    n = Need.objects.get()
    search(str(n.pk))
    m = Match.objects.get()
    assert m.donor == d and Notice.objects.filter(user=u).exists()
    url = f"/api/v1/requests/{n.pk}/"
    c.force_authenticate(u)
    assert c.post(url + "cancel/").status_code == 403
    assert c.post(url + "respond/", {"response": "Accept"}).status_code == 200
    assert c.post(url + "respond/", {"response": "Accept"}).status_code == 409
    d.refresh_from_db()
    assert d.last is None
    if withdraw:
        assert c.post(url + "withdraw/").status_code == 200
        assert Match.objects.get().status == "Withdrawn"
    else:
        c.force_authenticate(owner)
        assert c.post(url + "confirm-donation/", {"match": m.pk}).status_code == 200
        assert c.post(url + "confirm-donation/", {"match": m.pk}).status_code == 400
        n.refresh_from_db()
        assert (
            n.status == "Fulfilled" and n.event_set.filter(action="Confirmed").exists()
        )


def test_auth(mailoutbox):
    c = APIClient(enforce_csrf_checks=True)
    root = "/api/v1/auth/"
    email = "user@example.invalid"
    c.get("/api/v1/public/")
    assert c.post(root + "register/", {"email": email}).status_code == 403
    c.credentials(HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value)
    assert c.post(root + "register/", {"email": email}).status_code == 200
    data = dict(email=email, password="synthetic password")
    assert (
        c.post(root + "verify-email/", dict(data, code=mailoutbox[0].body)).status_code
        == 200
    )
    assert c.post(root + "login/", data).status_code == 200
    old = c.cookies["refresh"].value
    assert c.post(root + "refresh/").status_code == 200
    assert old != c.cookies["refresh"].value
    assert c.post(root + "logout/").status_code == 200
