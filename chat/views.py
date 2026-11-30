from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render

from .models import Message, Room


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'chat/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        return render(request, 'chat/login.html', {'error': 'Invalid username and/or password.'})

    return render(request, 'chat/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def home(request):
    error = None

    if request.method == 'POST':
        room_name = request.POST.get('room_name', '').strip()
        if not room_name:
            error = 'نام روم نمی‌تواند خالی باشد.'
        elif '/' in room_name or len(room_name) > 100:
            error = 'نام روم نباید شامل "/" باشد و باید حداکثر ۱۰۰ کاراکتر باشد.'
        else:
            Room.objects.get_or_create(name=room_name)
            return redirect('room', room_name=room_name)

    rooms = Room.objects.order_by('name')
    return render(request, 'chat/home.html', {'rooms': rooms, 'error': error})


@login_required
def room(request, room_name):
    room_obj, _ = Room.objects.get_or_create(name=room_name)

    # last 50 messages, shown oldest -> newest
    last_messages = (
        Message.objects.filter(room=room_obj)
        .select_related('user')
        .order_by('-timestamp')[:50]
    )
    messages = list(reversed(last_messages))

    return render(request, 'chat/room.html', {'room': room_obj, 'messages': messages})
