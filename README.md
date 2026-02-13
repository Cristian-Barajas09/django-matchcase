# Django Match case

the django-matchcase is a implementation for support match/case on django template language


## Quick start

1. Install django-matchcase app in INSTALLED_APPS

```python
INSTALLED_APPS = [
    ...,
    "django_matchcase",
]
```

2. load tags in your django templates

```html
{% load match_case %}
<html>
    ...
</html>
```

3. use the match/case tag

```html
{% load match_case %}
...
<div>
    {% match user.rol %}
        {% case "admin" %}
            Welcom admin!!!
        {% case "superadmin" %}
            Hi, Spiderman
        {% default %}
            Hi, {{ user.username }}
    {% endmatch %}
</div>
```

