from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Q
from datetime import date, timedelta
import json

from .forms import LoginForm
from .models import User
from tasks.models import Task


def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('index')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


@login_required
def profile_view(request):
    user = request.user
    days = date.today() - timedelta(days=90)

    # Загрузка на 30 дней вперёд
    heatmap_data = _get_heatmap_data(user, days, 120)
    chart_data = _get_chart_data(user, days, 120)

    context = {
        'profile_user': user,
        'heatmap_data': json.dumps(heatmap_data),
        'chart_data': json.dumps(chart_data),
        'daily_capacity': user.daily_capacity,
    }

    # print(f"[DEBUG] heatmap_json: {json.dumps(heatmap_data)}")
    return render(request, 'accounts/profile.html', context)


@login_required
def colleague_profile_view(request, user_id):
    """Просмотр профиля коллеги/подчинённого."""
    target_user = get_object_or_404(User, pk=user_id)
    current_user = request.user

    # Проверка прав: менеджер может смотреть подчинённых,
    # сотрудник — коллег по задаче
    allowed = False
    if current_user.is_admin or current_user == target_user:
        allowed = True
    elif current_user.is_manager:
        all_subs = current_user.get_all_subordinates()
        if target_user in all_subs:
            allowed = True
    # Коллеги по задаче
    if not allowed:
        my_task_ids = Task.objects.filter(assignee=current_user).values_list('id', flat=True)
        parent_ids = Task.objects.filter(id__in=my_task_ids).values_list('parent_task_id', flat=True)
        colleague_ids = Task.objects.filter(
            Q(parent_task_id__in=parent_ids) & ~Q(assignee=current_user)
        ).values_list('assignee_id', flat=True).distinct()
        if target_user.id in colleague_ids:
            allowed = True

    if not allowed:
        return redirect('index')

    today = date.today()
    heatmap_data = _get_heatmap_data(target_user, today, 30)
    chart_data = _get_chart_data(target_user, today, 30)

    context = {
        'profile_user': target_user,
        'heatmap_data': json.dumps(heatmap_data),
        'chart_data': json.dumps(chart_data),
        'daily_capacity': target_user.daily_capacity,
    }
    return render(request, 'accounts/colleague_profile.html', context)


def _get_heatmap_data(user, start_date, days):
    """Тепловая карта загрузки по дням."""
    data = []
    for i in range(days):
        day = start_date + timedelta(days=i)
        total = Task.objects.filter(
            assignee=user,
            status__in=['new', 'in_progress', 'completed', 'on_preview'],
            deadline__gte=day,
            created_at__date__lte=day,
        ).aggregate(total=Sum('estimated_hours'))['total'] or 0

        # Распределяем часы равномерно по дням задачи
        tasks = Task.objects.filter(
            assignee=user,
            status__in=['new', 'in_progress', 'completed', 'on_preview'],
            deadline__gte=day,
            created_at__date__lte=day,
        )
        day_hours = 0
        for task in tasks:
            task_start = task.created_at.date()
            task_days = max((task.deadline - task_start).days, 1)
            daily_hours = task.estimated_hours / task_days
            if task_start <= day <= task.deadline:
                day_hours += daily_hours

        data.append({
            'date': day.strftime('%Y-%m-%d'),
            'hours': round(day_hours, 1),
        })
    return data


def _get_chart_data(user, start_date, days):
    """Данные для графика загрузки."""
    labels = []
    values = []
    for i in range(days):
        day = start_date + timedelta(days=i)
        tasks = Task.objects.filter(
            assignee=user,
            status__in=['new', 'in_progress', 'completed', 'on_preview'],
            deadline__gte=day,
            created_at__date__lte=day,
        )
        day_hours = 0
        for task in tasks:
            task_start = task.created_at.date()
            task_days = max((task.deadline - task_start).days, 1)
            daily_hours = task.estimated_hours / task_days
            if task_start <= day <= task.deadline:
                day_hours += daily_hours

        labels.append(day.strftime('%d.%m'))
        values.append(round(day_hours, 1))
    return {'labels': labels, 'values': values}