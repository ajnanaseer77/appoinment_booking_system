from django.urls import path
from .views import (
    CreateBookingAPIView,
    CreateServiceAPIView,
    ProviderServiceListAPIView,
    ProviderBookingListAPIView,
    RegisterAPIView,
    LoginAPIView,
    ApproveProviderAPIView,
    SendCustomerOTPAPIView,
    VerifyCustomerOTPAPIView,
    SlotListAPIView,
    SlotCreateAPIView,
    CancelBookingAPIView,
    RescheduleBookingAPIView,
    AdminDashboardAPIView,
    AdminUserListAPIView,
    ProviderDashboardAPIView,
    ExportBookingsAPIView
)

urlpatterns = [
    path('register/', RegisterAPIView.as_view()),
    path('login/', LoginAPIView.as_view()),

    path('approve-provider/<int:user_id>/', ApproveProviderAPIView.as_view()),

    path('send-customer-otp/', SendCustomerOTPAPIView.as_view()),
    path('verify-customer-otp/', VerifyCustomerOTPAPIView.as_view()),

    path('slots/', SlotListAPIView.as_view()),
    path('slots/create/', SlotCreateAPIView.as_view()),

    path('services/create/', CreateServiceAPIView.as_view()),
    path('services/provider/<int:provider_id>/', ProviderServiceListAPIView.as_view()),

 
    path('bookings/create/', CreateBookingAPIView.as_view()),
    path('bookings/provider/', ProviderBookingListAPIView.as_view()),
    path('bookings/cancel/', CancelBookingAPIView.as_view()),
    path('bookings/reschedule/', RescheduleBookingAPIView.as_view()),

    path('dashboard/admin/', AdminDashboardAPIView.as_view()),
    path('admin/users/', AdminUserListAPIView.as_view()),
    path('dashboard/provider/', ProviderDashboardAPIView.as_view()),
    path('bookings/export/', ExportBookingsAPIView.as_view()),
]
