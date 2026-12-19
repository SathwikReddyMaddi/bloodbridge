import pytest
from django.utils.timezone import now
from datetime import timedelta
from rest_framework.test import APIClient
from bridge.models import User, Need
from bridge.tasks import search


@pytest.mark.django_db(transaction=True)
def test_private_profile_and_expiry():
    c = APIClient()
    assert c.get("/api/v1/dashboard/").status_code == 401
    u = User.objects.create_user("test", "test@example.invalid")
    c.force_authenticate(u)
    geo = dict(lat=17.4, lon=78.5, city="Hyderabad", state="Telangana", group="O-")
    result = c.post(
        "/api/v1/donors/profile/",
        dict(
            **geo,
            name="Fictional",
            birth="1995-01-01",
            postal="500001",
            radius=12,
            consent=True,
            available=True,
            alerts=True
        ),
        format="json",
    )
    assert result.status_code == 200 and result.data["eligible"]
    assert c.get("/api/v1/dashboard/").data["profile"]["radius"] == 12
    assert "Fictional" not in str(c.get("/api/v1/public/").data)
    n = Need.objects.create(
        **geo,
        owner=u,
        units=1,
        hospital="Demo",
        urgency="Urgent",
        component="Plasma",
        reference="case",
        due=now() - timedelta(minutes=1)
    )
    search(str(n.pk))
    n.refresh_from_db()
    assert n.status == "Expired"
