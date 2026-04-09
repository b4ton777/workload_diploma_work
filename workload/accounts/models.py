from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Администратор'),
        ('manager', 'Менеджер'),
        ('employee', 'Сотрудник'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='employee',
        verbose_name='Роль'
    )
    manager = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subordinates',
        verbose_name='Руководитель',
        limit_choices_to={'role': 'manager'}
    )
    position = models.CharField(
        max_length=200,
        blank=True,
        default='',
        verbose_name='Должность'
    )
    daily_capacity = models.FloatField(
        default=8.0,
        verbose_name='Норма часов в день'
    )
    monthly_capacity = models.FloatField(
        default=160.0,
        verbose_name='Норма часов в месяц'
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_manager(self):
        return self.role == 'manager'

    @property
    def is_employee(self):
        return self.role in ('employee', 'manager')

    @property
    def is_admin(self):
        return self.role == 'admin'

    def get_all_subordinates(self):
        """Рекурсивно получить всех подчинённых."""
        result = []
        direct = self.subordinates.all()
        for sub in direct:
            result.append(sub)
            result.extend(sub.get_all_subordinates())
        return result