import math
from django.db.models import Max
from datetime import timedelta
from django.db import connection, transaction
from django.utils.timezone import localdate, now
from django.core.cache import cache
from rest_framework.exceptions import ValidationError, PermissionDenied
from .models import Rule, Donor, Need, Match, Event, Notice

ACTIVE = ["Open", "Matching", "Partial"]


def screen(d):
    r = Rule.objects.last() or Rule()
    today = localdate()
    age = (
        today.year
        - d.birth.year
        - ((today.month, today.day) < (d.birth.month, d.birth.day))
    )
    last = max(
        filter(
            None, [d.last, d.match_set.aggregate(latest=Max("confirmed"))["latest"]]
        ),
        default=None,
    )
    date = max(
        filter(None, [d.deferred, last + timedelta(days=r.days) if last else None]),
        default=None,
    )
    reasons = [
        k
        for k, v in {
            "Inactive": not d.user.is_active,
            "Paused": not d.available,
            "Consent required": not d.consent,
            "Age": age < r.minimum_age,
            "Waiting period": date and date > today,
            "Committed": d.match_set.filter(
                status="Accepted", need__due__gt=now()
            ).exists(),
        }.items()
        if v
    ]
    return dict(
        eligible=not reasons,
        reasons=reasons,
        next_date=date,
        version=r.pk or 0,
        evaluated=now(),
    )


def nearby(n, r):
    qs = (
        Donor.objects.filter(
            group=n.group,
            available=True,
            alerts=True,
            consent=True,
            user__is_active=True,
        )
        .exclude(user=n.owner)
        .exclude(match__need=n)
    )
    if connection.vendor == "postgresql":
        sql = "ST_Distance(ST_Point(lon,lat,4326)::geography,ST_Point(%s,%s,4326)::geography)"
        return qs.extra(
            select={"meters": sql},
            select_params=[n.lon, n.lat],
            where=[
                "ST_DWithin(ST_Point(lon,lat,4326)::geography,ST_Point(%s,%s,4326)::geography,%s)",
                sql + " <= radius*1000",
            ],
            params=[n.lon, n.lat, r * 1000, n.lon, n.lat],
        ).select_related("user")
    result = []
    for d in qs:
        d.meters = 12742000 * math.asin(
            min(
                1,
                math.sqrt(
                    math.sin(math.radians(n.lat - d.lat) / 2) ** 2
                    + math.cos(math.radians(n.lat))
                    * math.cos(math.radians(d.lat))
                    * math.sin(math.radians(n.lon - d.lon) / 2) ** 2
                ),
            )
        )
        if d.meters <= 1000 * min(d.radius, r):
            result.append(d)
    return result


def notify(user, msg):
    from .tasks import deliver

    item = Notice.objects.create(user=user, message=msg)
    transaction.on_commit(
        lambda: deliver.apply_async(args=[item.pk], queue="notifications"), robust=True
    )


def schedule(n):
    from .tasks import search

    transaction.on_commit(
        lambda: search.apply_async(args=[str(n.pk)], queue=n.urgency.lower()),
        robust=True,
    )


def record(n, u, a):
    Event.objects.create(need=n, actor=u, action=a)
    transaction.on_commit(lambda: cache.delete("bridge:stats"), robust=True)


def close(n, status):
    n.status = status
    for m in n.match_set.filter(status__in=["Pending", "Accepted"]).select_related(
        "donor__user"
    ):
        notify(m.donor.user, status)
        m.status = "Expired" if m.status == "Pending" else "Not completed"
        m.save()
    n.save()


@transaction.atomic
def change(pk, user, action, data):
    n = Need.objects.select_for_update().get(pk=pk)
    if n.status not in ACTIVE or n.due <= now():
        raise ValidationError("Request closed or expired")
    if action == "cancel":
        if n.owner != user:
            raise PermissionDenied()
        close(n, "Cancelled")
    else:
        qs = n.match_set
        if action == "confirm-donation":
            if user != n.owner or (user.organization and not user.approved):
                raise PermissionDenied()
            m = qs.get(pk=data.get("match"), status="Accepted")
            d = Donor.objects.select_for_update().get(pk=m.donor_id)
            m.status = "Confirmed"
            m.confirmed = d.last = localdate()
            d.save()
            notify(d.user, "Donation confirmed")
        else:
            d = Donor.objects.select_for_update().get(user=user)
            m = qs.get(
                donor=d, status="Accepted" if action == "withdraw" else "Pending"
            )
            if action == "withdraw":
                m.status = "Withdrawn"
            elif data.get("response") == "Decline":
                m.status = "Declined"
            elif (
                data.get("response") == "Accept"
                and d.group == n.group
                and m.distance <= d.radius
                and screen(d)["eligible"]
                and qs.filter(status__in=["Accepted", "Confirmed"]).count() < n.units
            ):
                m.status = "Accepted"
            else:
                raise ValidationError("Unavailable or already committed")
            notify(n.owner, m.status)
        m.save()
        action = m.status
        count = qs.filter(status="Confirmed").count()
        if count >= n.units:
            close(n, "Fulfilled")
        else:
            if count:
                n.status = "Partial"
            if action in ["Withdrawn", "Declined"]:
                n.next_scan = now()
                n.step = 0
                schedule(n)
            n.save()
    record(n, user, action)
    return n
