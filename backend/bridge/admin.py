from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Donor, Rule, Report, Event, Need, Match, Notice


@admin.register(User)
class Accounts(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Demo organization", {"fields": ["organization", "approved"]}),
    )
    list_display = ["username", "is_active", "organization", "approved"]


@admin.register(Event, Need, Match, Notice)
class History(admin.ModelAdmin):
    def get_list_display(self, request):
        return [f.name for f in self.model._meta.fields]

    def has_change_permission(self, *args):
        return False

    def has_add_permission(self, *args):
        return False

    def has_delete_permission(self, *args):
        return False


admin.site.register([Rule, Donor, Report])
admin.site.site_header = "BloodBridge · Demo operations"
