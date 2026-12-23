from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.forms import modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import BookingForm, ProfileForm, RegisterForm, UserForm
from .models import Booking, EventType, Profile, Service

staff_only = staff_member_required(login_url="login")

def form_page(request, title, forms, button):
    return render(request, "booking/form.html", {"title": title, "forms": forms, "button": button})

def home(request):
    return render(request, "booking/home.html", {
        "events": EventType.objects.filter(is_active=True),
        "services": Service.objects.filter(is_active=True)})

def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        with transaction.atomic():
            login(request, form.save())
        return redirect("dashboard")
    return form_page(request, "Create your account", [form], "Register")

@login_required
def dashboard(request):
    qs = Booking.objects.all() if request.user.is_staff else Booking.objects.filter(customer=request.user)
    stats = qs.aggregate(
        booking_count=Count("id"),
        pending=Count("id", filter=Q(status="pending")),
        approved=Count("id", filter=Q(status="approved")),
        value=Sum("total", filter=Q(status__in=["approved", "completed"])))
    by_event = list(qs.values("event_type__name").annotate(n=Count("id")).order_by("-n")[:5])
    for row in by_event:
        row["width"] = round(row["n"] * 100 / by_event[0]["n"])
    related = qs.select_related("event_type", "customer")
    return render(request, "booking/dashboard.html", {
        "stats": stats, "by_event": by_event,
        "upcoming": related.filter(status="approved", event_date__gte=timezone.localdate()).order_by("event_date")[:5],
        "recent": related.order_by("-created_at")[:5]})

@login_required
def profile(request):
    obj = Profile.objects.filter(user=request.user).first() or Profile(user=request.user)
    forms = [UserForm(request.POST or None, instance=request.user),
             ProfileForm(request.POST or None, instance=obj)]
    if request.method == "POST" and all([f.is_valid() for f in forms]):
        for f in forms:
            f.save()
        messages.success(request, "Profile saved.")
        return redirect("profile")
    return form_page(request, "Your profile", forms, "Save profile")

@login_required
def book(request):
    form = BookingForm(request.POST or None)
    if form.is_valid():
        booking = form.save(commit=False)
        booking.customer = request.user
        booking.total = booking.event_type.price + sum(s.price for s in form.cleaned_data["services"])
        booking.save()
        form.save_m2m()
        messages.success(request, "Request sent. We will review it soon.")
        return redirect("my_bookings")
    return form_page(request, "Request a booking", [form], "Send request")

def booking_list(request, bookings, title):
    bookings = bookings.select_related("event_type", "customer__profile").prefetch_related("services")
    return render(request, "booking/bookings.html", {
        "bookings": bookings, "title": title, "statuses": Booking.Status.choices,
        "manage": request.resolver_match.url_name == "manage_bookings"})

@login_required
def my_bookings(request):
    return booking_list(request, Booking.objects.filter(customer=request.user), "My bookings")

@login_required
@require_POST
def cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk, customer=request.user, status__in=["pending", "approved"])
    booking.status = "cancelled"
    booking.save(update_fields=["status"])
    messages.success(request, "Booking cancelled.")
    return redirect("my_bookings")

@staff_only
def manage_bookings(request):
    bookings = Booking.objects.all()
    if status := request.GET.get("status"):
        bookings = bookings.filter(status=status)
    if q := request.GET.get("q", "").strip():
        bookings = bookings.filter(Q(customer__username__icontains=q) | Q(customer__first_name__icontains=q)
                                   | Q(event_type__name__icontains=q))
    return booking_list(request, bookings, "Booking requests")

@staff_only
@require_POST
def set_status(request, pk):
    new = request.POST.get("status")
    with transaction.atomic():
        # lock open bookings so two admins cannot approve the same slot
        list(Booking.objects.select_for_update().filter(status__in=["pending", "approved"]))
        booking = get_object_or_404(Booking, pk=pk)
        if new not in Booking.FLOW.get(booking.status, []):
            messages.error(request, "That status change is not allowed.")
        elif new == "approved" and booking.slot_taken():
            messages.error(request, "Another booking is already approved for that date and slot.")
        else:
            booking.status = new
            booking.save(update_fields=["status"])
            messages.success(request, f"Booking #{pk} is now {new}.")
    return redirect("manage_bookings")

CATALOG = {"events": (EventType, "Event types"), "services": (Service, "Services")}

@staff_only
def catalog(request, kind, pk=None):
    if kind not in CATALOG:
        raise Http404
    model, title = CATALOG[kind]
    obj = get_object_or_404(model, pk=pk) if pk else None
    Form = modelform_factory(model, fields=["name", "description", "price", "is_active"])
    form = Form(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect("catalog", kind)
    return render(request, "booking/catalog.html", {
        "title": title, "kind": kind, "items": model.objects.all(), "form": form, "editing": obj})
