from django.contrib import admin
from .models import Entry

@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "consignment_no", "customer_name", "location", "weight", "amount", "created_at")
    search_fields = ("consignment_no", "customer_name", "location")
    list_filter = ("location", "date")
    date_hierarchy = "date"
    readonly_fields = ("created_at", "updated_at", "created_by")
