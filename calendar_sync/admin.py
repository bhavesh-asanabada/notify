from django.contrib import admin
from .models import CalendarConnection, CalendarEvent


@admin.register(CalendarConnection)
class CalendarConnectionAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'updated_at', 'expiry']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['access_token',
                       'refresh_token', 'created_at', 'updated_at']

    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Credentials', {
            'fields': ('access_token', 'refresh_token', 'token_uri', 'client_id', 'client_secret', 'scopes', 'expiry'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ['summary', 'start_time', 'status',
                    'calendar_connection', 'last_synced']
    list_filter = ['status', 'is_all_day', 'start_time', 'last_synced']
    search_fields = ['summary', 'description', 'location', 'event_id']
    readonly_fields = ['event_id', 'created_at', 'updated_at', 'last_synced']
    date_hierarchy = 'start_time'

    fieldsets = (
        ('Event Details', {
            'fields': ('event_id', 'calendar_connection', 'summary', 'description', 'location', 'status')
        }),
        ('Timing', {
            'fields': ('start_time', 'end_time', 'timezone', 'is_all_day')
        }),
        ('Reminders', {
            'fields': ('reminders',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at', 'last_synced'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('calendar_connection__user')
