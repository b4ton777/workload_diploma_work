from django.contrib import admin
from .models import Task, AuctionBid


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'assignee', 'created_by', 'estimated_hours', 'deadline', 'is_auction')
    list_filter = ('status', 'is_auction', 'created_by')
    search_fields = ('title', 'description')


@admin.register(AuctionBid)
class AuctionBidAdmin(admin.ModelAdmin):
    list_display = ('task', 'employee', 'created_at')
    list_filter = ('task',)