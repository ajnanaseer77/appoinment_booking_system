from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone
from datetime import datetime, timedelta
from django.db.models import Count
from django.db.models.functions import TruncDate

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    Slot,
    EmailOTP,
    Service,
    Booking
)

from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    SlotSerializer,
    ServiceSerializer,
    BookingSerializer,
    BookingListSerializer,
    CancelBookingSerializer,
    RescheduleBookingSerializer,
    SendOTPSerializer,
    VerifyOTPSerializer,
    UserDetailSerializer,
    ProviderDetailSerializer
)

from .permissions import IsAdminRole
from .utils import generate_otp, send_booking_confirmation_email

User = get_user_model()

class RegisterAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"message": "Registered successfully", "user_id": user.id},
            status=status.HTTP_201_CREATED
        )

class LoginAPIView(TokenObtainPairView):
    serializer_class = LoginSerializer


class ApproveProviderAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, user_id):
        provider = get_object_or_404(
            User,
            id=user_id,
            role__name="PROVIDER"
        )

        if provider.is_verified:
            return Response({"message": "Already approved"}, status=400)

        provider.is_verified = True
        provider.verified_by = request.user
        provider.save()

        send_mail(
            "Provider Approved",
            "Your provider account has been approved.",
            "noreply@booking.com",
            [provider.email]
        )

        return Response({"message": "Provider approved"})

class SendCustomerOTPAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        customer = get_object_or_404(
            User,
            id=serializer.validated_data["customer_id"],
            role__name="CUSTOMER"
        )

        EmailOTP.objects.filter(
            user=customer,
            is_used=False
        ).update(is_used=True)

        otp = generate_otp()
        EmailOTP.objects.create(user=customer, otp=otp)

        send_mail(
            "OTP Verification",
            f"Your OTP is {otp}",
            "noreply@booking.com",
            [customer.email]
        )

        return Response({"message": "OTP sent"})


class VerifyCustomerOTPAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = get_object_or_404(
            User,
            email=serializer.validated_data["email"]
        )

        otp_obj = EmailOTP.objects.filter(
            user=user,
            is_used=False
        ).last()

        if not otp_obj or otp_obj.otp != serializer.validated_data["otp"]:
            return Response({"error": "Invalid OTP"}, status=400)

        if otp_obj.is_expired():
            return Response({"error": "OTP expired"}, status=400)

        otp_obj.is_used = True
        otp_obj.save()

        user.is_verified = True
        user.save()

        return Response({"message": "Email verified"})


class SlotCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if user.role.name != "PROVIDER" or not user.is_verified:
            return Response(
                {"error": "Only verified providers allowed"},
                status=403
            )

        serializer = SlotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(provider=user)

        return Response(
            {"message": "Slot created"},
            status=status.HTTP_201_CREATED
        )

class SlotListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        slots = Slot.objects.filter(is_active=True)
        serializer = SlotSerializer(slots, many=True)
        return Response(serializer.data)

class CreateServiceAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if user.role.name != "PROVIDER" or not user.is_verified:
            return Response(
                {"error": "Only verified providers allowed"},
                status=403
            )

        serializer = ServiceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(provider=user)

        return Response(
            {"message": "Service created", "service": serializer.data},
            status=201
        )

class ProviderServiceListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, provider_id):
        services = Service.objects.filter(
            provider_id=provider_id,
            is_active=True
        )
        serializer = ServiceSerializer(services, many=True)
        return Response(serializer.data)


class CreateBookingAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        customer = request.user

      
        if not customer.role or customer.role.name != "CUSTOMER":
            return Response({"error": "Only customers can book"}, status=status.HTTP_403_FORBIDDEN)

        if not customer.is_verified:
            return Response({"error": "Customer email not verified"}, status=status.HTTP_403_FORBIDDEN)

        serializer = BookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        provider = serializer.validated_data['provider']
        service = serializer.validated_data['service']
        slot = serializer.validated_data['slot']

        
        if not provider.role or provider.role.name != "PROVIDER" or not provider.is_verified:
            return Response({"error": "Invalid provider"}, status=status.HTTP_400_BAD_REQUEST)

        if slot.provider.id != provider.id:
            return Response({"error": "Slot does not belong to provider"}, status=status.HTTP_400_BAD_REQUEST)

       
        slot_dt = datetime.combine(slot.date, slot.start_time)
        if timezone.is_naive(slot_dt):
            slot_dt = timezone.make_aware(slot_dt)
        
        if slot_dt < timezone.now():
            return Response({"error": "Cannot book a time in the past"}, status=status.HTTP_400_BAD_REQUEST)


        booking = Booking.objects.create(
            customer=customer,
            provider=provider,
            service=service,
            slot=slot,
        )

        
        try:
            send_booking_confirmation_email(booking)
        except Exception:
            
            pass

        
        warning_message = None
        existing_bookings = Booking.objects.filter(
            customer=customer,
            slot__date=slot.date,
            slot__start_time=slot.start_time,
            status='CONFIRMED'
        ).exclude(id=booking.id)

        if existing_bookings.exists():
            warning_message = "Warning: You already have an appointment scheduled for this date and time."

        response_data = {
            "message": "Booking created successfully",
            "booking_id": booking.id,
            "date": str(slot.date),
            "time": f"{slot.start_time} - {slot.end_time}"
        }

        if warning_message:
            response_data["warning"] = warning_message

        return Response(response_data, status=status.HTTP_201_CREATED)


class ProviderBookingListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = request.user

        if provider.role.name != "PROVIDER":
            return Response({"error": "Unauthorized"}, status=403)

        bookings = Booking.objects.filter(
            provider=provider,
            status="CONFIRMED"
        ).order_by("slot__date", "slot__start_time")

        serializer = BookingListSerializer(bookings, many=True)
        return Response(serializer.data)

class CancelBookingAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CancelBookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = get_object_or_404(
            Booking,
            id=serializer.validated_data["booking_id"],
            customer=request.user
        )

        if booking.status == "CANCELLED":
            return Response({"message": "Already cancelled"}, status=200)

        booking.status = "CANCELLED"
        booking.is_active = False
        booking.save()

        return Response({"message": "Booking cancelled"})

class RescheduleBookingAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RescheduleBookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = get_object_or_404(
            Booking,
            id=serializer.validated_data["booking_id"],
            customer=request.user
        )

        new_slot = get_object_or_404(
            Slot,
            id=serializer.validated_data["new_slot_id"],
            is_active=True
        )

        booking.slot = new_slot
        booking.status = "CONFIRMED"
        booking.save()

        return Response({"message": "Booking rescheduled"})

class AdminDashboardAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
         
        thirty_days_ago = timezone.now() - timedelta(days=30)
        trends = Booking.objects.filter(
            created_at__gte=thirty_days_ago,
            status='CONFIRMED'
        ).annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')

        
        top_providers = Booking.objects.filter(
            status='CONFIRMED'
        ).values(
            'provider__username'
        ).annotate(
            total_bookings=Count('id')
        ).order_by('-total_bookings')[:5]

        return Response({
            "booking_trends": list(trends),
            "top_providers": list(top_providers)
        })

class AdminUserListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        users = User.objects.all().select_related('role').prefetch_related('services')
        
        data = []
        for user in users:
            if user.role and user.role.name == "PROVIDER":
                serializer = ProviderDetailSerializer(user)
            else:
                serializer = UserDetailSerializer(user)
            data.append(serializer.data)
            
        return Response(data)

class ProviderDashboardAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role.name != "PROVIDER":
            return Response({"error": "Unauthorized"}, status=403)

        
        upcoming = Booking.objects.filter(
            provider=user,
            status='CONFIRMED',
            slot__date__gte=timezone.now().date()
        ).order_by('slot__date', 'slot__start_time')

        serializer = BookingListSerializer(upcoming, many=True)
        
        return Response({
            "upcoming_appointments": serializer.data
        })

from .utils_export import generate_excel, generate_pdf, generate_html

class ExportBookingsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        
        
        if not user.is_superuser:
            if not user.role or user.role.name not in ["PROVIDER", "ADMIN"]:
                return Response({"error": "Unauthorized"}, status=403)

        if user.is_superuser or (user.role and user.role.name == "ADMIN"):
            bookings = Booking.objects.filter(status='CONFIRMED').order_by('-created_at')
        else:
            bookings = Booking.objects.filter(
                provider=user,
                status='CONFIRMED'
            ).order_by('-created_at')

        export_format = request.query_params.get('format', 'excel')

        if export_format == 'excel':
            try:
                excel_file = generate_excel(bookings)
                response = HttpResponse(
                    excel_file,
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = 'attachment; filename="bookings_report.xlsx"'
                return response
            except ImportError as e:
                return Response({"error": str(e)}, status=500)
            except Exception as e:
                return Response({"error": f"Error generating Excel: {str(e)}"}, status=500)

        elif export_format == 'pdf':
            try:
                pdf_file = generate_pdf(bookings)
                response = HttpResponse(
                    pdf_file,
                    content_type='application/pdf'
                )
                response['Content-Disposition'] = 'attachment; filename="bookings_report.pdf"'
                return response
            except ImportError as e:
                return Response({"error": str(e)}, status=500)
            except Exception as e:
                 return Response({"error": f"Error generating PDF: {str(e)}"}, status=500)

        elif export_format == 'html' or export_format == 'table':
            try:
                html_content = generate_html(bookings)
                return HttpResponse(html_content, content_type='text/html')
            except Exception as e:
                return Response({"error": f"Error generating HTML: {str(e)}"}, status=500)

        return Response({"error": "Invalid format"}, status=400)
