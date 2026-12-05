from datetime import timedelta
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.generic import DeleteView, ListView, UpdateView

from .forms import EntryForm
from .models import Entry

def _date(value):
    try:
        return parse_date(value)
    except ValueError:
        return None

def filtered_entries(request):
    qs = Entry.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        cond = Q(consignment_no__icontains=q) | Q(customer_name__icontains=q) | Q(location__icontains=q)
        if q.isdigit():
            cond |= Q(pk=int(q))
        qs = qs.filter(cond)
    start, end = _date(request.GET.get("from", "")), _date(request.GET.get("to", ""))
    if start:
        qs = qs.filter(date__gte=start)
    if end:
        qs = qs.filter(date__lte=end)
    return qs

@login_required
def dashboard(request):
    if request.method == "POST":
        form = EntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.created_by = request.user
            entry.save()
            messages.success(request, f"Entry {entry.pk} added.")
            return redirect(f"{reverse('dashboard')}#add")
    else:
        form = EntryForm()

    today = timezone.localdate()
    totals = Entry.objects.aggregate(n=Count("id"), weight=Sum("weight"), amount=Sum("amount"))
    total = totals["n"]

    start = today - timedelta(days=13)
    per_day = dict(Entry.objects.filter(date__range=(start, today)).values_list("date").annotate(c=Count("id")))
    days = [{"date": start + timedelta(days=i), "count": per_day.get(start + timedelta(days=i), 0)} for i in range(14)]
    peak = max([d["count"] for d in days] + [1])
    for d in days:
        d["pct"] = round(d["count"] / peak * 78, 1)

    locations = list(Entry.objects.values("location").annotate(n=Count("id")).order_by("-n", "location")[:6])
    for loc in locations:
        loc["pct"] = round(loc["n"] / (total or 1) * 100, 1)

    return render(request, "entries/dashboard.html", {
        "form": form,
        "total": total,
        "today_count": Entry.objects.filter(date=today).count(),
        "total_weight": totals["weight"] or 0,
        "total_amount": totals["amount"] or 0,
        "days": days,
        "locations": locations,
        "latest": Entry.objects.all()[:10],
    })

class EntryListView(LoginRequiredMixin, ListView):
    model = Entry
    template_name = "entries/entry_list.html"
    paginate_by = 20

    def get_queryset(self):
        return filtered_entries(self.request)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx["querystring"] = params.urlencode()
        ctx["filters"] = self.request.GET
        return ctx

class EntryUpdateView(LoginRequiredMixin, UpdateView):
    model = Entry
    form_class = EntryForm
    template_name = "entries/entry_form.html"
    success_url = reverse_lazy("entry_list")

    def form_valid(self, form):
        messages.success(self.request, "Changes saved.")
        return super().form_valid(form)

class EntryDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Entry
    template_name = "entries/confirm_delete.html"
    success_url = reverse_lazy("entry_list")

    def test_func(self):  # only staff / administrators may delete
        return self.request.user.is_staff

    def form_valid(self, form):
        messages.success(self.request, "Entry deleted.")
        return super().form_valid(form)

def _safe(value):
    """Stop spreadsheet apps from running text such as =SUM() as a formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value

@login_required
def export_xlsx(request):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Entries"
    ws.append(["Sr no", "Date", "Consignment no", "Customer name", "Location", "Weight (kg)", "Amount", "Entered on"])
    for e in filtered_entries(request).order_by("id").iterator():
        ws.append([e.pk, e.date, _safe(e.consignment_no), _safe(e.customer_name), _safe(e.location),
                   float(e.weight), float(e.amount),
                   timezone.localtime(e.created_at).replace(tzinfo=None)])
    for col, width in zip("ABCDEFGH", (8, 13, 18, 26, 18, 13, 13, 22)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        row[1].number_format = "DD MMM YYYY"
        row[7].number_format = "DD MMM YYYY HH:MM:SS"
    ws.freeze_panes = "A2"
    buf = BytesIO()
    wb.save(buf)
    response = HttpResponse(buf.getvalue(),
                            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="entries-{timezone.localdate()}.xlsx"'
    return response
