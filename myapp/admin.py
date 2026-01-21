from django.contrib import admin
from .models import Role, User, Slot, EmailOTP


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'is_active')


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'role', 'is_verified')
    list_filter = ('role', 'is_verified')
    search_fields = ('username', 'email')


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ('id', 'provider', 'start_time', 'end_time', 'is_active')
    list_filter = ('provider',)


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'otp', 'is_used', 'created_at')
