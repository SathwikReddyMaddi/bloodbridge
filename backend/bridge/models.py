from django.contrib.auth.models import AbstractUser
from django.db import models as m
from django.utils.timezone import now
from uuid import uuid4


def choices(s):
    return [(x, x) for x in s.split()]


groups = choices("A+ A- B+ B- O+ O- AB+ AB-")


class User(AbstractUser):
    email = m.EmailField(unique=True)
    organization = m.CharField(max_length=100, blank=True)
    approved = m.BooleanField(default=False)


class Rule(m.Model):
    minimum_age = m.PositiveIntegerField(default=18)
    days = m.PositiveIntegerField(default=90)


class Location(m.Model):
    group = m.CharField(max_length=3, choices=groups)
    city = m.CharField(max_length=60)
    state = m.CharField(max_length=60)
    lat = m.FloatField()
    lon = m.FloatField()

    class Meta:
        abstract = True


class Donor(Location):
    user = m.OneToOneField(User, on_delete=m.CASCADE)
    name = m.CharField(max_length=80)
    postal = m.CharField(max_length=12)
    birth = m.DateField()
    last = m.DateField(null=True, blank=True)
    deferred = m.DateField(null=True, blank=True)
    radius = m.PositiveIntegerField(default=25)
    available = m.BooleanField(default=True)
    consent = m.BooleanField(default=False)
    alerts = m.BooleanField(default=True)


class Need(Location):
    id = m.UUIDField(primary_key=True, default=uuid4)
    owner = m.ForeignKey(User, on_delete=m.CASCADE)
    reference = m.CharField(max_length=40)
    hospital = m.CharField(max_length=100)
    component = m.CharField(max_length=40)
    units = m.PositiveIntegerField()
    urgency = m.CharField(max_length=12, choices=choices("Critical Urgent Standard"))
    due = m.DateTimeField(db_index=True)
    description = m.CharField(max_length=300, blank=True)
    status = m.CharField(max_length=24, default="Open", db_index=True)
    created = m.DateTimeField(auto_now_add=True)
    next_scan = m.DateTimeField(default=now, null=True)
    step = m.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["owner", "reference", "due"], name="unique_case")
        ]


class Match(m.Model):
    donor = m.ForeignKey(Donor, on_delete=m.CASCADE)
    need = m.ForeignKey(Need, on_delete=m.CASCADE)
    status = m.CharField(max_length=24, default="Pending")
    distance = m.IntegerField()
    confirmed = m.DateField(null=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["donor", "need"], name="one_response"),
            m.UniqueConstraint(
                fields=["donor"], condition=m.Q(status="Accepted"), name="one_active"
            ),
        ]


class Event(m.Model):
    actor = m.ForeignKey(User, null=True, on_delete=m.SET_NULL)
    need = m.ForeignKey(Need, null=True, on_delete=m.SET_NULL)
    action = m.CharField(max_length=80)
    created = m.DateTimeField(auto_now_add=True)


class Notice(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    message = m.CharField(max_length=100)
    read = m.BooleanField(default=False)
    sent = m.BooleanField(default=False)
    created = m.DateTimeField(auto_now_add=True)


class Report(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    need = m.ForeignKey(Need, on_delete=m.CASCADE)
    reason = m.CharField(max_length=200)
    resolved = m.BooleanField(default=False)
