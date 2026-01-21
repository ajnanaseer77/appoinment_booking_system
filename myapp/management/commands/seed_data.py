import random
from datetime import timedelta, time
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth import get_user_model
from myapp.models import Role, Service, Slot, Booking

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with test data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding data...')
        
        # 1. Create Roles
        provider_role, _ = Role.objects.get_or_create(name='Provider')
        customer_role, _ = Role.objects.get_or_create(name='Customer')
        admin_role, _ = Role.objects.get_or_create(name='ADMIN')
        self.stdout.write(f'Roles checked/created: {provider_role}, {customer_role}, {admin_role}')

        # 2. Create Providers
        providers = []
        for i in range(1, 4):
            username = f'provider{i}'
            email = f'provider{i}@example.com'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'role': provider_role,
                    'is_staff': True  # Optional: logic dependent
                }
            )
            if created:
                user.set_password('pass1234')
                user.save()
            providers.append(user)
        self.stdout.write(f'Providers created: {[p.username for p in providers]}')

        # 3. Create Customers
        customers = []
        for i in range(1, 6):
            username = f'customer{i}'
            email = f'customer{i}@example.com'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'role': customer_role
                }
            )
            if created:
                user.set_password('pass1234')
                user.save()
            customers.append(user)
        self.stdout.write(f'Customers created: {[c.username for c in customers]}')

        # 4. Create Admin
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'role': admin_role,
                'is_staff': True,
                'is_superuser': True,
                'is_verified': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
        self.stdout.write(f'Admin user created: {admin_user.username}')

        # 4. Create Services
        service_names = ['General Checkup', 'Consultation', 'Therapy', 'Follow-up']
        for provider in providers:
            # Create 2 services per provider
            for _ in range(2):
                name = random.choice(service_names)
                Service.objects.get_or_create(
                    provider=provider,
                    name=f"{name} with {provider.username}",
                    defaults={
                        'price': random.randint(50, 200),
                        'duration': 60
                    }
                )
        self.stdout.write('Services created for all providers')

        # 5. Create Slots (Next 7 days)
        # 9 AM to 5 PM
        today = timezone.localdate()
        for provider in providers:
            for day_offset in range(7):
                current_date = today + timedelta(days=day_offset)
                for hour in range(9, 17): # 9 to 16 (4 PM start, ends at 5 PM)
                    start_time = time(hour, 0)
                    end_time = time(hour + 1, 0)
                    
                    Slot.objects.get_or_create(
                        provider=provider,
                        date=current_date,
                        start_time=start_time,
                        end_time=end_time
                    )
        self.stdout.write('Slots created for the next 7 days')

        # 6. Create Bookings
        # Randomly book some slots
        slots = Slot.objects.filter(is_active=True)
        # We will try to make some bookings
        # Just pick random slots and random customers
        
        # Shuffle slots to pick random ones
        all_slots = list(slots)
        random.shuffle(all_slots)
        
        bookings_to_create = 10
        count = 0
        
        for slot in all_slots:
            if count >= bookings_to_create:
                break
            
            # Check if already booked (handled by business logic usually, 
            # but here we just check if a Booking exists for this slot usually)
            if Booking.objects.filter(slot=slot).exists():
                continue

            customer = random.choice(customers)
            
            # Get a service for this provider
            services = Service.objects.filter(provider=slot.provider)
            if not services.exists():
                continue
            service = services.first()

            Booking.objects.create(
                customer=customer,
                provider=slot.provider,
                service=service,
                slot=slot,
                status='CONFIRMED'
            )
            count += 1
            
        self.stdout.write(f'Created {count} random bookings')
        self.stdout.write(self.style.SUCCESS('Database seeding completed successfully.'))
