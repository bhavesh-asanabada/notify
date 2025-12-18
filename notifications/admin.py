from django.contrib import admin
from .models import ScheduledNotification, SentNotification, NotificationError


@admin.register(ScheduledNotification)
class ScheduledNotificationAdmin(admin.ModelAdmin):
    list_display = ['event', 'phone_number', 'notification_time',
                    'reminder_minutes', 'status', 'created_at']
    list_filter = ['status', 'reminder_method',
                   'notification_time', 'created_at']
    search_fields = ['event__summary', 'phone_number', 'celery_task_id']
    readonly_fields = ['celery_task_id', 'created_at', 'updated_at']
    date_hierarchy = 'notification_time'

    fieldsets = (
        ('Event & Recipient', {
            'fields': ('event', 'phone_number')
        }),
        ('Reminder Details', {
            'fields': ('reminder_method', 'reminder_minutes', 'notification_time')
        }),
        ('Status', {
            'fields': ('status', 'celery_task_id')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('event__calendar_connection')


@admin.register(SentNotification)
class SentNotificationAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'delivery_status',
                    'sent_at', 'delivered_at', 'twilio_message_sid']
    list_filter = ['delivery_status', 'sent_at', 'delivered_at']
    search_fields = ['phone_number', 'twilio_message_sid', 'message_body']
    readonly_fields = ['scheduled_notification',
                       'twilio_message_sid', 'sent_at', 'delivered_at', 'read_at']
    date_hierarchy = 'sent_at'

    fieldsets = (
        ('Message Details', {
            'fields': ('scheduled_notification', 'twilio_message_sid', 'phone_number', 'message_body')
        }),
        ('Delivery Status', {
            'fields': ('delivery_status', 'error_code', 'error_message')
        }),
        ('Timestamps', {
            'fields': ('sent_at', 'delivered_at', 'read_at')
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('scheduled_notification__event')


@admin.register(NotificationError)
class NotificationErrorAdmin(admin.ModelAdmin):
    list_display = ['error_type', 'event',
                    'phone_number', 'created_at', 'resolved']
    list_filter = ['error_type', 'resolved', 'created_at']
    search_fields = ['event__summary', 'phone_number',
                     'error_message', 'field_value']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Error Details', {
            'fields': ('error_type', 'error_message', 'event', 'phone_number')
        }),
        ('Field Information', {
            'fields': ('field_name', 'field_value'),
            'classes': ('collapse',)
        }),
        ('Traceback', {
            'fields': ('traceback',),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('resolved', 'created_at')
        }),
    )

    actions = ['mark_as_resolved']

    def mark_as_resolved(self, request, queryset):
        updated = queryset.update(resolved=True)
        self.message_user(request, f'{updated} errors marked as resolved.')
    mark_as_resolved.short_description = "Mark selected errors as resolved"
