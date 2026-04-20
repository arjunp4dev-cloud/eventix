from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import register_user, login_user, EventViewSet, book_ticket, validate_ticket, dashboard_data, hold_seats, resell_ticket

router = DefaultRouter()
router.register(r'events', EventViewSet)

urlpatterns = [
    path('register/', register_user, name='register'),
    path('login/', login_user, name='login'),
    path('book/', book_ticket, name='book'),
    path('hold_seats/', hold_seats, name='hold_seats'),
    path('tickets/<str:ticket_id>/resell/', resell_ticket, name='resell_ticket'),
    path('validate/', validate_ticket, name='validate'),
    path('dashboard/', dashboard_data, name='dashboard'),
    path('', include(router.urls)),
]
