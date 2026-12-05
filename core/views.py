from django.contrib import messages
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect, render

from .forms import TestRecordForm
from .models import TestRecord


def home(request):
    """Serve the frontend build, or the demo form during development.

    POST submissions to the form are validated, saved, and redirected back so
    a refresh does not resubmit them.
    """
    # Serve the production Vite bundle from Django so the SPA and session API
    # share an origin. Keep the form available when no frontend build exists.
    frontend_index = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if request.method == "GET" and frontend_index.is_file():
        return HttpResponse(frontend_index.read_text(encoding="utf-8"))
    if request.method == "POST":
        form = TestRecordForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Your record was saved to Supabase.")
            return redirect("core:home")
    else:
        form = TestRecordForm()

    # Meta.ordering already returns the newest records first.
    records = TestRecord.objects.all()

    return render(request, "home.html", {"form": form, "records": records})
