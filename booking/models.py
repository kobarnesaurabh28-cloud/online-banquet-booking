from django.conf import settings
from django.db import models

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True)

class Item(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField("available for booking", default=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (₹{self.price})"

class EventType(Item):
    pass

class Service(Item):
    pass

class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    class Slot(models.TextChoices):
        LUNCH = "lunch", "Lunch"
        DINNER = "dinner", "Dinner"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    event_type = models.ForeignKey(EventType, on_delete=models.PROTECT)
    services = models.ManyToManyField(Service, blank=True)
    event_date = models.DateField()
    slot = models.CharField(max_length=10, choices=Slot.choices)
    guests = models.PositiveIntegerField()
    notes = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # price at booking time
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    # which status changes are allowed
    FLOW = {"pending": ["approved", "rejected", "cancelled"],
            "approved": ["completed", "cancelled"]}

    def next_statuses(self):
        return [(s, self.Status(s).label) for s in self.FLOW.get(self.status, [])]

    def slot_taken(self):
        return Booking.objects.filter(event_date=self.event_date, slot=self.slot,
                                      status=self.Status.APPROVED).exclude(pk=self.pk).exists()
