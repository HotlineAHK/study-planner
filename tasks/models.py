from django.conf import settings
from django.db import models
from django.utils import timezone


class Task(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    subject = models.CharField("Предмет", max_length=80)
    title = models.CharField("Задание", max_length=160)
    due = models.DateField("Срок сдачи")
    done = models.BooleanField(default=False)

    class Meta:
        ordering = ["done", "due", "id"]

    @property
    def overdue(self):
        return not self.done and self.due < timezone.localdate()

    def __str__(self):
        return self.title
