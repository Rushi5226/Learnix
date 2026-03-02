from django.contrib import admin
from .models import Room, RoomMember, Message


class RoomMemberInline(admin.TabularInline):
    model = RoomMember
    extra = 0
    readonly_fields = ('user', 'joined_at')


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('sender', 'content', 'message_type', 'timestamp')
    can_delete = False


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display  = ('name', 'room_id', 'created_by', 'is_active', 'created_at', 'member_count')
    list_filter   = ('is_active', 'created_at')
    search_fields = ('name', 'room_id', 'created_by__username')
    readonly_fields = ('room_id', 'created_at')
    inlines       = [RoomMemberInline, MessageInline]

    def member_count(self, obj):
        return obj.members.count()
    member_count.short_description = 'Members'


@admin.register(RoomMember)
class RoomMemberAdmin(admin.ModelAdmin):
    list_display  = ('user', 'room', 'joined_at')
    search_fields = ('user__username', 'room__name')
    list_filter   = ('joined_at',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display  = ('sender', 'room', 'message_type', 'short_content', 'timestamp')
    list_filter   = ('message_type', 'timestamp')
    search_fields = ('sender__username', 'room__name', 'content')
    readonly_fields = ('sender', 'room', 'content', 'message_type', 'timestamp')

    def short_content(self, obj):
        return obj.content[:60] + '...' if len(obj.content) > 60 else obj.content
    short_content.short_description = 'Message'
