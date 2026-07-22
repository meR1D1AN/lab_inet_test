"""Landing page views."""

from __future__ import annotations

from django.shortcuts import render


def index(request):
    return render(
        request,
        'site/index.html',
        {
            'developer_name': 'Никита',
            'github_url': 'https://github.com/meR1D1AN',
            'title': 'Никита | Backend-разработчик',
        },
    )
