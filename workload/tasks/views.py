from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.db.models import Sum, Q
from django.contrib import messages
from datetime import date, timedelta
import json

from .models import Task, AuctionBid
from .forms import TaskForm, SubtaskForm, TaskEditForm, AuctionBidForm, TaskStatusForm
from accounts.models import User


# ===================== МЕНЕДЖЕР =====================

@login_required
def manager_dashboard(request):
    """Главная панель менеджера."""
    user = request.user
    if not user.is_manager:
        return redirect('tasks:employee_tasks')

    subordinates = User.objects.filter(manager=user)
    created_tasks = Task.objects.filter(created_by=user, parent_task__isnull=True)

    active_tasks = created_tasks.filter(status__in=['new', 'in_progress', 'on_review'])
    completed_tasks = created_tasks.filter(status='completed')
    auction_tasks = created_tasks.filter(is_auction=True, auction_resolved=False)

    context = {
        'subordinates': subordinates,
        'active_tasks': active_tasks,
        'completed_tasks': completed_tasks,
        'auction_tasks': auction_tasks,
    }
    return render(request, 'tasks/manager_dashboard.html', context)


@login_required
def task_create(request):
    """Создание задачи менеджером."""
    user = request.user
    if not user.is_manager:
        return HttpResponseForbidden()

    if request.method == 'POST':
        form = TaskForm(request.POST, manager=user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = user
            if task.is_auction:
                task.assignee = None
            task.save()
            messages.success(request, 'Задача успешно создана.')
            return redirect('tasks:manager_dashboard')
    else:
        form = TaskForm(manager=user)

    return render(request, 'tasks/task_create.html', {'form': form})


@login_required
def task_edit(request, task_id):
    """Редактирование задачи менеджером."""
    user = request.user
    task = get_object_or_404(Task, pk=task_id)

    if task.created_by != user and not user.is_admin:
        return HttpResponseForbidden()

    if request.method == 'POST':
        form = TaskEditForm(request.POST, instance=task, manager=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Задача обновлена.')
            return redirect('tasks:task_detail', task_id=task.id)
    else:
        form = TaskEditForm(instance=task, manager=user)

    return render(request, 'tasks/task_edit.html', {'form': form, 'task': task})


@login_required
def task_detail(request, task_id):
    """Детали задачи."""
    task = get_object_or_404(Task, pk=task_id)
    user = request.user

    subtasks = task.subtasks.all()
    can_create_subtask = (user.is_manager and
                          (task.assignee == user or task.created_by == user))
    can_edit = (task.created_by == user)

    # Форма изменения статуса для сотрудника
    status_form = None
    if task.assignee == user:
        status_form = TaskStatusForm(initial={'status': task.status})

    if request.method == 'POST' and task.assignee == user:
        status_form = TaskStatusForm(request.POST)
        if status_form.is_valid():
            task.status = status_form.cleaned_data['status']
            task.save()
            messages.success(request, 'Статус задачи обновлён.')
            return redirect('tasks:task_detail', task_id=task.id)

    # Коллеги по задаче (для сотрудника)
    colleagues = []
    if task.parent_task:
        sibling_tasks = Task.objects.filter(parent_task=task.parent_task).exclude(assignee=user)
        colleague_ids = sibling_tasks.values_list('assignee_id', flat=True).distinct()
        colleagues = User.objects.filter(id__in=colleague_ids)

    context = {
        'task': task,
        'subtasks': subtasks,
        'can_create_subtask': can_create_subtask,
        'can_edit': can_edit,
        'status_form': status_form,
        'colleagues': colleagues,
    }
    return render(request, 'tasks/task_detail.html', context)


@login_required
def subtask_create(request, parent_id):
    """Создание подзадачи."""
    user = request.user
    parent_task = get_object_or_404(Task, pk=parent_id)

    if not user.is_manager:
        return HttpResponseForbidden()

    if request.method == 'POST':
        form = SubtaskForm(request.POST, manager=user)
        if form.is_valid():
            subtask = form.save(commit=False)
            subtask.created_by = user
            subtask.parent_task = parent_task
            if subtask.is_auction:
                subtask.assignee = None
            subtask.save()
            messages.success(request, 'Подзадача создана.')
            return redirect('tasks:task_detail', task_id=parent_task.id)
    else:
        form = SubtaskForm(manager=user)

    return render(request, 'tasks/subtask_create.html', {
        'form': form,
        'parent_task': parent_task
    })


@login_required
def subordinates_list(request):
    """Список подчинённых менеджера."""
    user = request.user
    if not user.is_manager:
        return HttpResponseForbidden()

    subordinates = User.objects.filter(manager=user)

    # Считаем текущую загрузку для каждого подчинённого
    sub_data = []
    for sub in subordinates:
        active_hours = Task.objects.filter(
            assignee=sub,
            status__in=['new', 'in_progress']
        ).aggregate(total=Sum('estimated_hours'))['total'] or 0
        sub_data.append({
            'user': sub,
            'active_hours': active_hours,
            'has_subordinates': sub.subordinates.exists(),
        })

    return render(request, 'tasks/subordinates_list.html', {'sub_data': sub_data})


@login_required
def subordinate_detail(request, user_id):
    """Детали подчинённого: его подчинённые и задачи."""
    user = request.user
    target = get_object_or_404(User, pk=user_id)

    # Проверка, что target — подчинённый текущего пользователя (прямо или рекурсивно)
    if not user.is_manager:
        return HttpResponseForbidden()

    all_subs = user.get_all_subordinates()
    if target not in all_subs and target != user:
        return HttpResponseForbidden()

    target_subordinates = User.objects.filter(manager=target)
    target_tasks = Task.objects.filter(assignee=target)

    # Задачи, распределённые между подчинёнными target
    sub_tasks = {}
    for sub in target_subordinates:
        sub_tasks[sub] = Task.objects.filter(assignee=sub, status__in=['new', 'in_progress', 'on_review'])

    context = {
        'target': target,
        'target_subordinates': target_subordinates,
        'target_tasks': target_tasks,
        'sub_tasks': sub_tasks,
    }
    return render(request, 'tasks/subordinate_detail.html', context)


@login_required
def employee_profile(request, user_id):
    """Профиль сотрудника с тепловой картой и графиком."""
    user = request.user
    target = get_object_or_404(User, pk=user_id)

    # Проверяем доступ
    if not user.is_manager and user != target:
        return HttpResponseForbidden()
    if user.is_manager:
        all_subs = user.get_all_subordinates()
        if target not in all_subs and target != user:
            return HttpResponseForbidden()

    days = date.today() - timedelta(days=90)
    from accounts.views import _get_heatmap_data, _get_chart_data

    heatmap_data = _get_heatmap_data(target, days, 120)
    chart_data = _get_chart_data(target, date.today() - timedelta(days=14), 30)

    active_tasks = Task.objects.filter(assignee=target, status__in=['new', 'in_progress'])
    total_active_hours = active_tasks.aggregate(total=Sum('estimated_hours'))['total'] or 0

    context = {
        'target': target,
        'heatmap_data': json.dumps(heatmap_data),
        'chart_data': json.dumps(chart_data),
        'daily_capacity': target.daily_capacity,
        'active_tasks': active_tasks,
        'total_active_hours': total_active_hours,
    }
    return render(request, 'tasks/employee_profile.html', context)


# ===================== АУКЦИОН =====================

@login_required
def auction_list(request):
    """Список задач на аукционе для сотрудника."""
    user = request.user

    # Показываем аукционы от менеджера текущего сотрудника
    auctions = Task.objects.filter(
        is_auction=True,
        auction_resolved=False,
        created_by=user.manager
    ) if user.manager else Task.objects.none()

    # Уже поданные заявки
    my_bids = AuctionBid.objects.filter(employee=user).values_list('task_id', flat=True)

    context = {
        'auctions': auctions,
        'my_bids': list(my_bids),
    }
    return render(request, 'tasks/auction_list.html', context)


@login_required
def auction_detail(request, task_id):
    """Подробности аукциона и подача заявки."""
    task = get_object_or_404(Task, pk=task_id, is_auction=True)
    user = request.user

    existing_bid = AuctionBid.objects.filter(task=task, employee=user).first()

    if request.method == 'POST' and not existing_bid:
        form = AuctionBidForm(request.POST)
        if form.is_valid():
            bid = form.save(commit=False)
            bid.task = task
            bid.employee = user
            bid.save()
            messages.success(request, 'Ваша заявка подана!')
            return redirect('tasks:auction_list')
    else:
        form = AuctionBidForm()

    context = {
        'task': task,
        'form': form,
        'existing_bid': existing_bid,
        'bids': task.bids.all() if user == task.created_by else None,
    }
    return render(request, 'tasks/auction_detail.html', context)


@login_required
def auction_resolve(request, task_id):
    """Менеджер выбирает исполнителя из аукциона."""
    task = get_object_or_404(Task, pk=task_id, is_auction=True)
    user = request.user

    if task.created_by != user:
        return HttpResponseForbidden()

    bids = task.bids.all().select_related('employee')

    if request.method == 'POST':
        chosen_bid_id = request.POST.get('chosen_bid')
        if chosen_bid_id:
            bid = get_object_or_404(AuctionBid, pk=chosen_bid_id, task=task)
            task.assignee = bid.employee
            task.auction_resolved = True
            task.save()
            messages.success(request, f'Задача назначена на {bid.employee.get_full_name() or bid.employee.username}')
            return redirect('tasks:manager_dashboard')

    context = {
        'task': task,
        'bids': bids,
    }
    return render(request, 'tasks/auction_resolve.html', context)


# ===================== СОТРУДНИК =====================

@login_required
def employee_tasks(request):
    """Задачи сотрудника."""
    user = request.user
    active_tasks = Task.objects.filter(assignee=user, status__in=['new', 'in_progress', 'on_review'])
    completed_tasks = Task.objects.filter(assignee=user, status='completed')

    context = {
        'active_tasks': active_tasks,
        'completed_tasks': completed_tasks,
    }
    return render(request, 'tasks/employee_tasks.html', context)


@login_required
def task_list(request):
    """Все задачи (для менеджера — созданные, для сотрудника — назначенные)."""
    user = request.user
    if user.is_manager:
        tasks = Task.objects.filter(Q(created_by=user) | Q(assignee=user))
    else:
        tasks = Task.objects.filter(assignee=user)

    context = {'tasks': tasks}
    return render(request, 'tasks/task_list.html', context)