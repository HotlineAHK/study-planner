from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


def signup(request):
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "form.html", {"form": form, "heading": "Регистрация", "action": "Создать аккаунт"})


@login_required
def home(request):
    today = timezone.localdate()
    tasks = Task.objects.filter(owner=request.user)
    filters = {
        "all": ("Все", tasks),
        "open": ("В работе", tasks.filter(done=False)),
        "late": ("Просрочено", tasks.filter(done=False, due__lt=today)),
        "done": ("Готово", tasks.filter(done=True)),
    }
    selected = request.GET.get("show", "all")
    if selected not in filters:
        selected = "all"
    return render(request, "home.html", {
        "tasks": filters[selected][1], "filters": filters, "selected": selected, "today": today,
    })


def own_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if task.owner_id != request.user.pk:
        raise PermissionDenied
    return task


@login_required
def edit(request, pk=None):
    task = Task(owner=request.user) if pk is None else own_task(request, pk)
    form = TaskForm(request.POST if request.method == "POST" else None, instance=task)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("home")
    return render(request, "form.html", {
        "form": form, "heading": "Изменить задачу" if pk else "Новая задача", "action": "Сохранить",
    })


@login_required
@require_POST
def toggle(request, pk):
    task = own_task(request, pk)
    task.done = not task.done
    task.save(update_fields=["done"])
    return redirect("home")


@login_required
def delete(request, pk):
    task = own_task(request, pk)
    if request.method == "POST":
        task.delete()
        return redirect("home")
    return render(request, "form.html", {
        "task": task, "heading": "Удалить задачу?", "action": "Удалить",
    })


def csrf_failure(request, reason=""):
    return render(request, "403.html", status=403)
