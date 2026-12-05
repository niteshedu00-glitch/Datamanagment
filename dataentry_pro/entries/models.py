from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

class Entry(models.Model):
    """One consignment entry. Sr no is the entry's id; 'Entered on' is created_at."""
    date = models.DateField(default=timezone.localdate)
    consignment_no = models.CharField(
        "Consignment no", max_length=50, unique=True,
        error_messages={"unique": "This consignment number is already entered."})
    customer_name = models.CharField("Customer name", max_length=150)
    location = models.CharField(max_length=100)
    weight = models.DecimalField("Weight (kg)", max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="entries")

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "entries"
        indexes = [models.Index(fields=["date"]), models.Index(fields=["location"])]

    @property
    def sr_no(self):
        return self.pk

    def __str__(self):
        return f"{self.consignment_no} · {self.customer_name}"
