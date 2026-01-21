import random
from django.core.mail import send_mail
from django.conf import settings

def generate_otp():
    return str(random.randint(100000, 999999))




def send_booking_confirmation_email(booking):
    subject = "Booking Confirmation"
    message = (
        f"Hello {booking.customer.username},\n\n"
        f"Your appointment has been confirmed.\n\n"
        f"Provider: {booking.provider.username}\n"
        f"Service: {booking.service.name}\n"
        f"Time: {booking.slot.start_time} - {booking.slot.end_time}\n\n"
        f"Thank you for using our platform."
    )

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [booking.customer.email],
        fail_silently=False
    )
