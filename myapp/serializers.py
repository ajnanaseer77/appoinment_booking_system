from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    Role,
    Slot,
    Service,
    Booking,
    EmailOTP
)

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    role = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password",
            "role",
            "profile_image"
        ]
        extra_kwargs = {"password": {"write_only": True}}

    def validate_role(self, value):
        if value not in ["ADMIN", "PROVIDER", "CUSTOMER"]:
            raise serializers.ValidationError("Invalid role")
        return value

    def create(self, validated_data):
        role_name = validated_data.pop("role")
        role = Role.objects.get(name=role_name)

        user = User.objects.create_user(
            **validated_data,
            role=role,
            is_verified=False
        )
        return user

class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user

        if user.role and user.role.name == "PROVIDER" and not user.is_verified:
            raise serializers.ValidationError("Provider not approved")

        if user.role and user.role.name == "CUSTOMER" and not user.is_verified:
            raise serializers.ValidationError("Customer email not verified")

        return data

class SlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = Slot
        fields = [
            "id",
            "date",
            "start_time",
            "end_time"
        ]

    def validate(self, data):
        if data["start_time"] >= data["end_time"]:
            raise serializers.ValidationError("End time must be after start time")
        return data

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "price",
            "duration"
        ]


from rest_framework import serializers
from .models import Booking, Slot

class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = [
            'id',
            'provider',
            'service',
            'slot',
        ]



class BookingListSerializer(serializers.ModelSerializer):
    service = ServiceSerializer()

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer",
            "provider",
            "slot",
            "service",
            "status",
            "created_at"
        ]

class CancelBookingSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()

class RescheduleBookingSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    new_slot_id = serializers.IntegerField()

class SendOTPSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

class UserDetailSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.name', read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'role_name',
            'profile_image',
            'is_verified',
            'is_active',
            'created_at'
        ]

class ProviderDetailSerializer(UserDetailSerializer):
    services = ServiceSerializer(many=True, read_only=True)
    
    class Meta(UserDetailSerializer.Meta):
        fields = UserDetailSerializer.Meta.fields + ['services']
