from django.urls import path
from . import views as v

urlpatterns = [
    path("", v.dashboard, name="dashboard"),
    path("entries/", v.EntryListView.as_view(), name="entry_list"),
    path("entries/export/", v.export_xlsx, name="entry_export"),
    path("entries/<int:pk>/edit/", v.EntryUpdateView.as_view(), name="entry_update"),
    path("entries/<int:pk>/delete/", v.EntryDeleteView.as_view(), name="entry_delete"),
]
