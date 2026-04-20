from rest_framework import viewsets, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Sum, F, Count
from django.utils import timezone
from datetime import timedelta
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, Event, Ticket, SeatHold
from .serializers import UserSerializer, EventSerializer, TicketSerializer

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    # expect 'name', 'email', 'password'
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'success': True, 'message': 'Registration successful'}, status=status.HTTP_201_CREATED)
    return Response({'success': False, 'message': 'Registration failed. Please fill all fields properly.', 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    email = request.data.get('email')
    password = request.data.get('password')
    # username is stored as email
    user = authenticate(username=email, password=password)
    if user:
        refresh = RefreshToken.for_user(user)
        return Response({
            'success': True,
            'message': 'Login successful',
            'token': str(refresh.access_token), # Sending only access token as 'token' to map with frontend easily
            'user': {'email': user.email, 'role': user.role}
        })
    return Response({'success': False, 'message': 'Invalid credentials. Please try again.'}, status=status.HTTP_401_UNAUTHORIZED)

class IsOrganizerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.role == User.Role.ORGANIZER

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [IsOrganizerOrReadOnly]

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_data(request):
    if request.user.role != User.Role.ORGANIZER and not request.user.is_superuser:
        return Response({'success': False, 'message': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
        
    events = Event.objects.all()
    events_data = []
    total_rev = 0
    total_tix = 0
    
    for event in events:
        # Sum of seats booked for this event
        tix = Ticket.objects.filter(event=event).aggregate(total_seats=Sum('seats'))['total_seats'] or 0
        attendees = Ticket.objects.filter(event=event, scanned=True).aggregate(total_seats=Sum('seats'))['total_seats'] or 0
        rev = tix * event.price
        
        total_tix += tix
        total_rev += rev
        
        events_data.append({
            'id': event.id,
            'title': event.title,
            'date': event.date,
            'ticketsSold': tix,
            'attendees': attendees,
            'revenue': rev
        })
        
    return Response({
        'success': True,
        'totalRevenue': total_rev,
        'totalTicketsSold': total_tix,
        'fraudCount': 0, # Placeholder
        'events': events_data
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def book_ticket(request):
    event_id = request.data.get('eventId')
    seats_data = request.data.get('seats', 1)
    
    if isinstance(seats_data, list):
        seat_identifiers = [str(s.get('id', '')) for s in seats_data if 'id' in s]
        seat_count = len(seat_identifiers) or 1
    else:
        seat_identifiers = []
        try:
            seat_count = int(seats_data)
        except (ValueError, TypeError):
            seat_count = 1
            
    try:
        # Phase 2: Concurrency Control - Lock the event row to prevent double-booking
        event = Event.objects.select_for_update().get(id=event_id)
        
        # Verify seats aren't already securely taken
        if seat_identifiers:
            existing_tickets = Ticket.objects.filter(event=event)
            booked_so_far = []
            for t in existing_tickets:
                if t.seat_identifiers:
                    booked_so_far.extend(t.seat_identifiers)
                    
            overlap = set(seat_identifiers).intersection(set(booked_so_far))
            if overlap:
                return Response({'success': False, 'message': f'Seats {", ".join(overlap)} have already been booked.'}, status=status.HTTP_400_BAD_REQUEST)
        
        ticket = Ticket.objects.create(
            user=request.user,
            event=event,
            seats=seat_count,
            seat_identifiers=seat_identifiers
        )
        
        # Clear the hold since it's purchased
        SeatHold.objects.filter(user=request.user, event=event).delete()
        
        return Response({'success': True, 'ticketId': ticket.ticket_id})
    except Event.DoesNotExist:
        return Response({'success': False, 'message': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'success': False, 'message': 'Invalid ticket'}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def hold_seats(request):
    event_id = request.data.get('eventId')
    seats_data = request.data.get('seats', [])
    seat_identifiers = [str(s.get('id', '')) for s in seats_data if 'id' in s] if isinstance(seats_data, list) else []
    
    if not seat_identifiers:
        return Response({'success': False, 'message': 'No seats provided'})
        
    try:
        event = Event.objects.get(id=event_id)
        
        # Check if anyone ELSE holds these seats or booked them
        active_holds = SeatHold.objects.filter(event=event, expires_at__gt=timezone.now()).exclude(user=request.user)
        held_so_far = []
        for h in active_holds:
            held_so_far.extend(h.seat_identifiers)
            
        booked_so_far = []
        for t in Ticket.objects.filter(event=event):
            booked_so_far.extend(t.seat_identifiers)
            
        total_unavailable = set(held_so_far).union(set(booked_so_far))
        overlap = set(seat_identifiers).intersection(total_unavailable)
        
        if overlap:
            return Response({'success': False, 'message': f'Seats {", ".join(overlap)} are currently unavailable.'})
            
        # Create hold
        SeatHold.objects.filter(user=request.user, event=event).delete() # clear old holds
        SeatHold.objects.create(
            user=request.user,
            event=event,
            seat_identifiers=seat_identifiers,
            expires_at=timezone.now() + timedelta(minutes=5)
        )
        
        return Response({'success': True})
    except Event.DoesNotExist:
        return Response({'success': False, 'message': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def resell_ticket(request, ticket_id):
    try:
        # Require a lock to avoid race conditions exactly when gatekeeper verifies
        ticket = Ticket.objects.select_for_update().get(ticket_id=ticket_id, user=request.user)
        if ticket.scanned:
            return Response({'success': False, 'message': 'Ticket already scanned, cannot be resold.'}, status=status.HTTP_400_BAD_REQUEST)
            
        ticket.delete() # Deleting natively removes the row, freeing the seats
        return Response({'success': True, 'message': 'Ticket completely refunded and returned to general pool.'})
    except Ticket.DoesNotExist:
        return Response({'success': False, 'message': 'Ticket not found or unauthorized.'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_ticket(request):
    # logic... (omitted to keep chunk small, just appending to file)
    if request.user.role not in [User.Role.ORGANIZER, User.Role.GATEKEEPER] and not request.user.is_superuser:
        return Response({'success': False, 'message': 'Unauthorized role.'}, status=status.HTTP_403_FORBIDDEN)
        
    ticket_id = request.data.get('ticketId')
    try:
        ticket = Ticket.objects.get(ticket_id=ticket_id)
        if ticket.scanned:
            return Response({'success': False, 'status': 'ALREADY_SCANNED', 'message': 'Warning! Ticket UUID already scanned at gate.'})
        
        # Valid and not scanned
        ticket.scanned = True
        ticket.save()
        return Response({'success': True, 'status': 'VALID', 'message': 'Ticket validated. Proceed to entry.'})
    except Ticket.DoesNotExist:
        return Response({'success': False, 'status': 'INVALID', 'message': 'Invalid QR Code. Fraudulent ticket detected.'})
