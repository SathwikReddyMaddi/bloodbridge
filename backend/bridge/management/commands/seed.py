from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.timezone import now, localdate
from datetime import timedelta, date
from bridge.models import User, Need, Donor, groups, Rule, Match
from bridge.services import record, notify, schedule


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **options):
        if User.objects.filter(username="fixture-0").exists():
            raise CommandError("Fixtures already installed")
        Rule.objects.get_or_create(minimum_age=18, days=90)
        donors = []
        for i in range(56):
            user = User.objects.create_user(
                "fixture-" + str(i), f"volunteer{i}@example.invalid"
            )
            donors.append(
                Donor.objects.create(
                    user=user,
                    name=f"Demo volunteer {i}",
                    group=groups[i % 8][0],
                    birth=date(1990, 1, 1),
                    city="Hyderabad",
                    state="Telangana",
                    postal="500001",
                    lat=17.385 + i % 6 * 0.006,
                    lon=78.487 - i % 4 * 0.007,
                    consent=True,
                    available=i % 7 != 0,
                    last=localdate() - timedelta(days=20) if i % 5 == 0 else None,
                )
            )
        for i in range(15):
            owner = User.objects.create_user(
                "org-" + str(i),
                f"org{i}@example.invalid",
                organization=f"Synthetic centre {i}",
                approved=i % 2 == 0,
            )
            n = Need.objects.create(
                owner=owner,
                group=groups[i % 8][0],
                hospital=f"Synthetic centre {i}",
                city="Hyderabad",
                state="Telangana",
                lat=17.385,
                lon=78.487,
                units=1 + i % 3,
                reference=f"BB-{i}",
                urgency=["Critical", "Urgent", "Standard"][i % 3],
                component=["Whole blood", "Plasma", "Platelets"][i % 3],
                due=now() + timedelta(hours=i * 3 + 3),
                status=["Fulfilled", "Cancelled", "Expired"][i] if i < 3 else "Open",
            )
            record(n, owner, n.status)
            if i == 0:
                Match.objects.create(
                    need=n,
                    donor=donors[0],
                    distance=0,
                    confirmed=donors[0].last,
                    status="Confirmed",
                )
                notify(owner, "Donation confirmed")
            if i >= 3:
                schedule(n)
