import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from api.models import Event, User

print("Creating mock events...")
events = [
    { 'title': 'Neon Nights Festival', 'date': 'April 10, 2026', 'location': 'Downtown Arena', 'price': 150, 'image': 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80', 'description': 'Experience the greatest electronic music festival of the decade with world-renowned DJs.' },
    { 'title': 'Tech Innovation Summit', 'date': 'May 15, 2026', 'location': 'Silicon Valley Center', 'price': 299, 'image': 'https://images.unsplash.com/photo-1505373877841-8d25f7d46678?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80', 'description': 'Join industry leaders and visionaries to discuss the future of AI and technology.' },
    { 'title': 'Classical Symphony', 'date': 'June 20, 2026', 'location': 'Grand Concert Hall', 'price': 85, 'image': 'https://images.unsplash.com/photo-1514525253161-7a46d19cd819?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80', 'description': "An elegant evening featuring Beethoven's 9th Symphony performed by the National Orchestra." }
]

for ev in events:
    Event.objects.update_or_create(title=ev['title'], defaults=ev)

print("Creating mock users...")
User.objects.update_or_create(email='admin@eventix.com', defaults={'username': 'admin@eventix.com', 'role': User.Role.ORGANIZER, 'is_staff': True, 'is_superuser': True})
u = User.objects.get(email='admin@eventix.com')
u.set_password('admin123')
u.save()

User.objects.update_or_create(email='gatekeeper@eventix.com', defaults={'username': 'gatekeeper@eventix.com', 'role': User.Role.GATEKEEPER})
u = User.objects.get(email='gatekeeper@eventix.com')
u.set_password('gatekeeper123')
u.save()

print("Done!")
