from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid
import random
import string

class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        ORGANIZER = 'ORGANIZER', 'Organizer'
        GATEKEEPER = 'GATEKEEPER', 'Gatekeeper'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)

class Event(models.Model):
    title = models.CharField(max_length=200)
    date = models.CharField(max_length=100) # e.g. "April 10, 2026"
    location = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    capacity = models.IntegerField(default=60)
    image = models.URLField(max_length=500)
    description = models.TextField()

    def __str__(self):
        return self.title

class Ticket(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    ticket_id = models.CharField(max_length=50, unique=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='tickets')
    seats = models.IntegerField(default=1)
    seat_identifiers = models.JSONField(default=list, blank=True)
    scanned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            rand_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=9))
            self.ticket_id = f'TKT-{rand_str}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.ticket_id

class SeatHold(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    seat_identifiers = models.JSONField(default=list)
    expires_at = models.DateTimeField()

    def __str__(self):
        return f"Hold by {self.user.username} for {self.event.title}"
