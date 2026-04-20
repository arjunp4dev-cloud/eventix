from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import User, Event, Ticket, SeatHold
from django.utils import timezone

class UserSerializer(serializers.ModelSerializer):
    username = serializers.CharField(required=False)
    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(queryset=User.objects.all(), message="A user with this email already exists.")]
    )
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data.get('email'), # using email as username
            email=validated_data.get('email'),
            password=validated_data.get('password')
        )
        # Custom setting name if 'name' was provided (but username/first_name)
        if 'name' in self.initial_data:
            user.first_name = self.initial_data['name']
            user.save()
        return user

class EventSerializer(serializers.ModelSerializer):
    booked_seats = serializers.SerializerMethodField()
    held_seats = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = '__all__'

    def get_booked_seats(self, obj):
        seats = []
        for ticket in obj.tickets.all():
            if ticket.seat_identifiers:
                seats.extend(ticket.seat_identifiers)
        return seats
        
    def get_held_seats(self, obj):
        seats = []
        # Find active holds
        active_holds = SeatHold.objects.filter(event=obj, expires_at__gt=timezone.now())
        for hold in active_holds:
            if hold.seat_identifiers:
                seats.extend(hold.seat_identifiers)
        return list(set(seats))

class TicketSerializer(serializers.ModelSerializer):
    event_details = EventSerializer(source='event', read_only=True)
    class Meta:
        model = Ticket
        fields = ['id', 'uuid', 'ticket_id', 'user', 'event', 'seats', 'scanned', 'created_at', 'event_details']
        read_only_fields = ['uuid', 'ticket_id', 'user', 'scanned', 'created_at']
