"""Pages of a small blog, full of mistakes on purpose. Never run it. They are listed in expected.toml."""
import os

import requests
import yaml
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.views.decorators.csrf import csrf_exempt

from .models import Author, Post


def search(request):
    words = request.GET["q"]
    posts = Post.objects.raw("SELECT * FROM blog_post WHERE title LIKE '%" + words + "%'")
    return render(request, "search.html", {"posts": posts})


def archive(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM blog_post WHERE year = %s" % request.GET.get("year"))
        return JsonResponse({"posts": cursor.fetchall()})


def backup(request):
    os.system("tar czf backup.tgz " + request.POST["folder"])
    return HttpResponse("done")


def download(request):
    return HttpResponse(open("media/" + request.GET["name"], "rb"))


def preview(request):
    return HttpResponse(requests.get(request.GET["link"], timeout=5).text)


def after_login(request):
    return redirect(request.GET["next"])


def greeting(request):
    return HttpResponse(mark_safe("<p>Hello " + request.GET["name"] + "</p>"))


def title(request):
    name = request.GET["name"]
    return HttpResponse(f"<h1>{name}</h1>")


@csrf_exempt
def comment(request):
    return HttpResponse(status=201)


def import_posts(request):
    return JsonResponse(yaml.load(request.body, Loader=yaml.Loader))


def authors(request):
    names = []
    for post in Post.objects.all():
        author = Author.objects.get(id=post.author_id)
        names.append(author.name)
    return JsonResponse({"names": names})


def safe_search(request):
    """Written the right way: nothing may be reported here."""
    posts = Post.objects.filter(title__icontains=request.GET["q"]).select_related("author")
    return render(request, "search.html", {"posts": posts, "names": [p.author.name for p in posts]})


def safe_archive(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM blog_post WHERE year = %s", [request.GET["year"]])
        return JsonResponse({"posts": cursor.fetchall()})


def safe_title(request):
    return HttpResponse(format_html("<h1>{}</h1>", request.GET["name"]))


def safe_export(request):
    return HttpResponse(f"name,{request.GET['name']}", content_type="text/csv")
