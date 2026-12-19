from celery import shared_task
from django.db import transaction
from django.utils.timezone import now
from datetime import timedelta
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Need, Match, Notice
from .services import ACTIVE, nearby, screen, notify, record, close, schedule

retry = dict(autoretry_for=(Exception,), retry_backoff=True, max_retries=4)


@shared_task(**retry)
@transaction.atomic
def deliver(pk):
    item = Notice.objects.select_for_update().get(pk=pk)
    if not item.sent:
        async_to_sync(get_channel_layer().group_send)(
            f"user{item.user_id}", {"type": "update"}
        )
        item.sent = True
        item.save()


@shared_task(**retry)
@transaction.atomic
def search(pk):
    n = Need.objects.select_for_update().get(pk=pk)
    if n.status not in ACTIVE:
        return
    if n.due <= now():
        close(n, "Expired")
        record(n, None, "Expired")
        return
    if not n.next_scan or n.next_scan > now():
        return
    if n.match_set.filter(status__in=["Accepted", "Confirmed"]).count() >= n.units:
        n.next_scan = None
        n.save()
        return
    radii = [5, 10, 25, 50]
    for d in nearby(n, radii[n.step]):
        if screen(d)["eligible"]:
            Match.objects.create(need=n, donor=d, distance=round(d.meters / 1000))
            notify(d.user, "New nearby request")
    if n.status == "Open":
        n.status = "Matching"
    n.step += 1
    n.next_scan = now() + timedelta(minutes=5) if n.step < len(radii) else None
    n.save()
    record(n, None, "Matching")


@shared_task
def scan():
    from django.db.models import Q

    for n in Need.objects.filter(
        Q(next_scan__lte=now()) | Q(due__lte=now()), status__in=ACTIVE
    ).order_by("due"):
        schedule(n)
    for pk in Notice.objects.filter(sent=False).values_list("pk", flat=True)[:500]:
        deliver.apply_async(args=[pk], queue="notifications")
