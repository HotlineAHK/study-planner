from datetime import timedelta
from secrets import token_urlsafe

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from .models import Task


class PlannerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice")
        cls.bob = User.objects.create_user(username="bob")

    def setUp(self):
        self.client.force_login(self.alice)
        self.today = timezone.localdate()
        self.data = {"subject": "Python", "title": "Сдать проект", "due": self.today.isoformat()}

    def test_guest(self):
        self.client.logout()
        for url in ("/", "/new/", "/tasks/1/edit/"):
            self.assertRedirects(self.client.get(url), "/login/?next=" + url)

    def test_accounts(self):
        password = token_urlsafe(18)
        self.client.logout()
        self.assertRedirects(self.client.post("/signup/", {
            "username": "student", "password1": password, "password2": password,
        }), "/")
        self.assertContains(self.client.get("/"), "student")
        self.assertRedirects(self.client.post("/logout/"), "/login/")
        self.assertEqual(self.client.get("/").status_code, 302)
        form = self.client.post("/login/", {"username": "student", "password": "wrong"})
        self.assertTrue(form.context["form"].errors)
        self.assertRedirects(self.client.post("/login/", {"username": "student", "password": password}), "/")

    def test_crud(self):
        self.assertRedirects(self.client.post("/new/", {**self.data, "owner": self.bob.pk}), "/")
        task = Task.objects.get()
        self.assertEqual(task.owner, self.alice)
        self.assertContains(self.client.get("/"), task.title)
        url = f"/tasks/{task.pk}/"
        self.assertRedirects(self.client.post(url + "edit/", {**self.data, "title": "Новый текст"}), "/")
        self.assertContains(self.client.get(url + "delete/"), "Новый текст")
        self.assertRedirects(self.client.post(url + "delete/"), "/")
        self.assertFalse(Task.objects.exists())

    def test_invalid_input(self):
        for changes in ({"due": "2026-02-31"}, {"title": "  "}, {"subject": "a" * 81}):
            response = self.client.post("/new/", {**self.data, **changes})
            self.assertTrue(response.context["form"].errors)
        self.assertFalse(Task.objects.exists())

    def test_access(self):
        other = Task.objects.create(owner=self.bob, **self.data)
        self.assertNotContains(self.client.get("/"), other.title)
        for action in ("toggle", "edit", "delete"):
            self.assertContains(self.client.post(f"/tasks/{other.pk}/{action}/", self.data),
                                "Доступ запрещён", status_code=403)
        self.assertContains(self.client.get("/tasks/999/edit/"), "не найдена", status_code=404)
        self.assertTrue(Task.objects.filter(pk=other.pk, done=False).exists())

    def test_filters(self):
        late = Task.objects.create(owner=self.alice, title="Долг", subject="SQL",
                                   due=self.today - timedelta(days=1))
        Task.objects.create(owner=self.alice, **self.data)
        url = f"/tasks/{late.pk}/toggle/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(list(self.client.get("/?show=late").context["tasks"]), [late])
        self.client.post(url)
        self.assertContains(self.client.get("/?show=done"), "Долг")
        for tab in ("late", "open"):
            self.assertNotContains(self.client.get("/?show=" + tab), "Долг")
        self.client.post(url)
        self.assertContains(self.client.get("/?show=late"), "Долг")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertContains(client.post("/new/", self.data), "Доступ запрещён", status_code=403)

    def test_title_is_escaped(self):
        self.data["title"] = "<b>Отчёт</b>"
        self.client.post("/new/", self.data)
        page = self.client.get("/?show=unknown")
        self.assertContains(page, "&lt;b&gt;Отчёт&lt;/b&gt;")
        self.assertNotContains(page, "<b>Отчёт</b>")

    def test_foreign_task_stays_unchanged(self):
        task = Task.objects.create(owner=self.bob, **self.data)
        url = f"/tasks/{task.pk}/edit/"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.data["title"] = "Попытка замены"
        self.assertEqual(self.client.post(url, self.data).status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.title, "Сдать проект")
        self.assertEqual(task.owner, self.bob)

    def test_server_error_page(self):
        from django.test import RequestFactory
        from django.views.defaults import server_error

        response = server_error(RequestFactory().get("/"))
        self.assertContains(response, "Ошибка сервера", status_code=500)
