from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from .models import Entry

User = get_user_model()
PW = "pass12345!x"

def make(n=1, **kw):
    data = dict(date=date.today(), consignment_no=f"CN{n}", customer_name="Sharma Traders",
                location="Lucknow", weight="10.50", amount="500")
    data.update(kw)
    return Entry.objects.create(**data)

class EntryTests(TestCase):
    def setUp(self):
        self.clerk = User.objects.create_user("clerk", password=PW)
        self.staff = User.objects.create_user("boss", password=PW, is_staff=True)

    def test_login_required(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_dashboard_numbers(self):
        make(1); make(2, location="Delhi", weight="4.50", amount="250")
        self.client.login(username="clerk", password=PW)
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["total"], 2)
        self.assertEqual(r.context["today_count"], 2)
        self.assertEqual(r.context["total_amount"], 750)
        self.assertEqual(len(r.context["days"]), 14)

    def test_add_entry_and_duplicate(self):
        self.client.login(username="clerk", password=PW)
        post = {"date": "2026-01-05", "consignment_no": "cn77", "customer_name": "  Gupta   Stores ",
                "location": "new  delhi", "weight": "12.5", "amount": "900"}
        self.assertEqual(self.client.post(reverse("dashboard"), post).status_code, 302)
        e = Entry.objects.get()
        self.assertEqual((e.consignment_no, e.customer_name, e.location, e.created_by), ("CN77", "Gupta Stores", "New Delhi", self.clerk))
        r = self.client.post(reverse("dashboard"), post)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "already entered")
        self.assertEqual(Entry.objects.count(), 1)

    def test_negative_values_rejected(self):
        self.client.login(username="clerk", password=PW)
        r = self.client.post(reverse("dashboard"), {"date": "2026-01-05", "consignment_no": "X1",
            "customer_name": "A", "location": "B", "weight": "-1", "amount": "5"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Entry.objects.count(), 0)

    def test_delete_is_staff_only(self):
        e = make()
        self.client.login(username="clerk", password=PW)
        self.assertEqual(self.client.post(reverse("entry_delete", args=[e.pk])).status_code, 403)
        self.client.login(username="boss", password=PW)
        self.assertEqual(self.client.post(reverse("entry_delete", args=[e.pk])).status_code, 302)
        self.assertFalse(Entry.objects.exists())

    def test_search_and_excel_export(self):
        make(1); make(2, customer_name="=HYPERLINK(1)", consignment_no="CN2")
        self.client.login(username="clerk", password=PW)
        r = self.client.get(reverse("entry_list"), {"q": "sharma"})
        self.assertEqual(len(r.context["object_list"]), 1)
        r = self.client.get(reverse("entry_export"))
        ws = load_workbook(BytesIO(r.content)).active
        self.assertEqual(ws.max_row, 3)
        self.assertEqual(ws["D3"].data_type, "s")
