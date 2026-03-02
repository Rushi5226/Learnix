from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('create/', views.create_room, name='create_room'),
    path('join/', views.join_room, name='join_room'),
    path('<str:room_id>/', views.room_detail, name='room_detail'),
    path('<str:room_id>/send/', views.send_message, name='send_message'),
    path('<str:room_id>/poll/', views.poll_messages, name='poll_messages'),
    path('<str:room_id>/end/', views.end_session, name='end_session'),
    path('<str:room_id>/leave/', views.leave_room, name='leave_room'),
]
