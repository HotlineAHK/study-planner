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
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()

    return render(request, "form.html", {
        "form": form,
        "heading": "Регистрация",
        "action": "Создать аккаунт",
    })


@login_required
def home(request):
    today = timezone.localdate()
    tasks = Task.objects.filter(owner=request.user)
    selected = request.GET.get("show")

    if selected == "open":
        tasks = tasks.filter(done=False)
    elif selected == "late":
        tasks = tasks.filter(done=False, due__lt=today)
    elif selected == "done":
        tasks = tasks.filter(done=True)
    else:
        selected = "all"

    return render(request, "home.html", {
        "tasks": tasks,
        "selected": selected,
        "today": today,
    })


def own_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if task.owner_id != request.user.pk:
        raise PermissionDenied
    return task


@login_required
def edit(request, pk=None):
    if pk is None:
        task = Task(owner=request.user)
        heading = "Новая задача"
    else:
        task = own_task(request, pk)
        heading = "Изменить задачу"

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect("home")
    else:
        form = TaskForm(instance=task)

    return render(request, "form.html", {
        "form": form,
        "heading": heading,
        "action": "Сохранить",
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
        "task": task,
        "heading": "Удалить задачу?",
        "action": "Удалить",
    })


def csrf_failure(request, reason=""):
    return render(request, "403.html", status=403)
