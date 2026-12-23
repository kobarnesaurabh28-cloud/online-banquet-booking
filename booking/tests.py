from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Booking, EventType

class BookingFlowTest(TestCase):
    def test_book_approve_and_block_clash(self):
        event = EventType.objects.create(name="Wedding", price=50000)
        User.objects.create_user("cust", password="pass12345!")
        User.objects.create_user("boss", password="pass12345!", is_staff=True)
        data = {"event_type": event.pk, "event_date": date.today() + timedelta(30),
                "slot": "dinner", "guests": 200}
        self.client.login(username="cust", password="pass12345!")
        self.client.post("/book/", data)
        self.client.post("/book/", data)
        first, second = Booking.objects.order_by("pk")
        self.client.login(username="boss", password="pass12345!")
        for b in (first, second):
            self.client.post(f"/manage/{b.pk}/status/", {"status": "approved"})
        first.refresh_from_db(); second.refresh_from_db()
        self.assertEqual((first.status, second.status), ("approved", "pending"))
