"""Run only inside an isolated Compose CI database after seed."""

import os
import time
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.cache import cache
from bridge.models import Need, Notice

cache.set("ci:smoke", "connected", 60)
assert cache.get("ci:smoke") == "connected"
for attempt in range(60):
    if (
        Need.objects.filter(status="Matching").count() == 12
        and Notice.objects.filter(sent=True, message="New nearby request").exists()
    ):
        print("All urgency queues processed seeded cases and delivered a notice")
        break
    time.sleep(2)
else:
    raise RuntimeError("Matching or notification queues did not drain")
