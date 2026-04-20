from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Event, Ticket, SeatHold

admin.site.register(User, UserAdmin)
admin.site.register(Event)
admin.site.register(Ticket)
admin.site.register(SeatHold)
