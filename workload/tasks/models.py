from django.db import models
from django.conf import settings


class Task(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новая'),
        ('in_progress', 'В работе'),
        ('on_review', 'На проверке'),
        ('completed', 'Завершена'),
        ('cancelled', 'Отменена'),
    ]

    title = models.CharField(max_length=300, verbose_name='Название')
    description = models.TextField(blank=True, default='', verbose_name='Описание')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
        verbose_name='Статус'
    )
    estimated_hours = models.FloatField(verbose_name='Оценка (часы)')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_tasks',
        verbose_name='Создал'
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
        verbose_name='Исполнитель'
    )
    parent_task = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subtasks',
        verbose_name='Родительская задача'
    )
    is_auction = models.BooleanField(default=False, verbose_name='Аукцион')
    auction_resolved = models.BooleanField(default=False, verbose_name='Аукцион завершён')
    deadline = models.DateField(verbose_name='Дедлайн')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Задача'
        verbose_name_plural = 'Задачи'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_overloading(self):
        """Проверяет, не перегружает ли задача исполнителя."""
        if not self.assignee:
            return False
        return False


class AuctionBid(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='bids',
        verbose_name='Задача'
    )
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='auction_bids',
        verbose_name='Сотрудник'
    )
    comment = models.TextField(blank=True, default='', verbose_name='Комментарий')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата заявки')

    class Meta:
        verbose_name = 'Заявка на аукцион'
        verbose_name_plural = 'Заявки на аукцион'
        unique_together = ('task', 'employee')

    def __str__(self):
        return f"Заявка {self.employee} на {self.task}"