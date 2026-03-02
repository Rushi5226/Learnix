from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Room, RoomMember, Message
import json


@login_required
def dashboard(request):
    # Rooms the user created
    created_rooms = Room.objects.filter(created_by=request.user, is_active=True)
    # Rooms the user has joined
    joined_rooms = RoomMember.objects.filter(
        user=request.user
    ).exclude(
        room__created_by=request.user
    ).select_related('room').filter(room__is_active=True)

    return render(request, 'rooms/dashboard.html', {
        'created_rooms': created_rooms,
        'joined_rooms': joined_rooms,
    })


@login_required
def create_room(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, 'Please enter a room name.')
            return redirect('dashboard')

        room = Room.objects.create(name=name, created_by=request.user)
        # Creator also becomes a member automatically
        RoomMember.objects.create(room=room, user=request.user)
        messages.success(request, f'Room "{name}" created! Share the code: {room.room_id}')
        return redirect('room_detail', room_id=room.room_id)

    return redirect('dashboard')


@login_required
def join_room(request):
    if request.method == 'POST':
        room_id = request.POST.get('room_id', '').strip().upper()
        if not room_id:
            messages.error(request, 'Please enter a room code.')
            return redirect('dashboard')

        try:
            room = Room.objects.get(room_id=room_id, is_active=True)
        except Room.DoesNotExist:
            messages.error(request, 'Invalid room code or room has ended.')
            return redirect('dashboard')

        # Add user as member if not already
        RoomMember.objects.get_or_create(room=room, user=request.user)
        return redirect('room_detail', room_id=room.room_id)

    return redirect('dashboard')


@login_required
def room_detail(request, room_id):
    room = get_object_or_404(Room, room_id=room_id)

    # If room is ended, kick them out
    if not room.is_active:
        return render(request, 'rooms/room_ended.html', {'room': room})

    # Only members can enter
    is_member = RoomMember.objects.filter(room=room, user=request.user).exists()
    if not is_member:
        messages.error(request, 'You are not a member of this room.')
        return redirect('dashboard')

    members = RoomMember.objects.filter(room=room).select_related('user')
    messages_list = Message.objects.filter(room=room).select_related('sender')
    is_creator = room.created_by == request.user

    return render(request, 'rooms/room_detail.html', {
        'room': room,
        'members': members,
        'messages_list': messages_list,
        'is_creator': is_creator,
    })


@login_required
@require_POST
def send_message(request, room_id):
    room = get_object_or_404(Room, room_id=room_id, is_active=True)

    # Only members can send
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        return JsonResponse({'error': 'Not a member'}, status=403)

    data = json.loads(request.body)
    content = data.get('content', '').strip()
    message_type = data.get('message_type', 'chat')

    if not content:
        return JsonResponse({'error': 'Empty message'}, status=400)

    if message_type not in ['chat', 'note']:
        message_type = 'chat'

    msg = Message.objects.create(
        room=room,
        sender=request.user,
        content=content,
        message_type=message_type
    )

    return JsonResponse({
        'id': msg.id,
        'sender': msg.sender.get_full_name() or msg.sender.username,
        'content': msg.content,
        'message_type': msg.message_type,
        'timestamp': msg.timestamp.strftime('%H:%M'),
    })


@login_required
def poll_messages(request, room_id):
    room = get_object_or_404(Room, room_id=room_id)

    # Check if room ended — tell the frontend
    if not room.is_active:
        return JsonResponse({'session_ended': True})

    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        return JsonResponse({'error': 'Not a member'}, status=403)

    last_id = request.GET.get('last_id', 0)

    new_messages = Message.objects.filter(
        room=room, id__gt=last_id
    ).select_related('sender')

    # Also return current participant list with each poll
    members = RoomMember.objects.filter(room=room).select_related('user')

    return JsonResponse({
        'session_ended': False,
        'messages': [
            {
                'id': msg.id,
                'sender': msg.sender.get_full_name() or msg.sender.username,
                'content': msg.content,
                'message_type': msg.message_type,
                'timestamp': msg.timestamp.strftime('%H:%M'),
                'is_mine': msg.sender == request.user,
            }
            for msg in new_messages
        ],
        'members': [
            {
                'username': m.user.username,
                'full_name': m.user.get_full_name() or m.user.username,
            }
            for m in members
        ],
    })


@login_required
@require_POST
def leave_room(request, room_id):
    room = get_object_or_404(Room, room_id=room_id)

    # Creator can't leave — they can only end
    if room.created_by == request.user:
        messages.error(request, 'As the host, use End Session instead of leaving.')
        return redirect('room_detail', room_id=room_id)

    RoomMember.objects.filter(room=room, user=request.user).delete()
    messages.success(request, f'You have left "{room.name}".')
    return redirect('dashboard')

@login_required
@require_POST
def end_session(request, room_id):
    room = get_object_or_404(Room, room_id=room_id)

    # Only creator can end the session
    if room.created_by != request.user:
        return JsonResponse({'error': 'Only the creator can end this session'}, status=403)

    room.is_active = False
    room.save()

    return JsonResponse({'success': True})
