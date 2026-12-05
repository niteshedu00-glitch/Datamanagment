import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from entries.models import Entry

LOC = ["Lucknow", "Delhi", "Mumbai", "Kanpur", "Jaipur", "Pune"]
CUS = ["Sharma Traders", "Verma & Sons", "Kumar Logistics", "Gupta Stores", "Singh Exports", "Mishra Agro"]

class Command(BaseCommand):
    help = "Add sample entries for the last 14 days (for demos only)."

    def handle(self, *args, **opts):
        rnd = random.Random(7)
        n = Entry.objects.count()
        today = timezone.localdate()
        for back in range(13, -1, -1):
            for _ in range(rnd.randint(1, 4)):
                n += 1
                Entry.objects.create(
                    date=today - timedelta(days=back), consignment_no=f"CN{1000 + n}",
                    customer_name=rnd.choice(CUS), location=rnd.choice(LOC),
                    weight=Decimal(rnd.randint(500, 9500)) / 100, amount=Decimal(rnd.randint(200, 3000)))
        self.stdout.write(self.style.SUCCESS(f"Sample entries added. Total: {Entry.objects.count()}"))
