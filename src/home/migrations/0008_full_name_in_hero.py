"""Older sites were seeded with "Johanna L" in the homepage intro; use her full name."""

import re

from django.db import migrations

SHORT = re.compile(r"Johanna L(?![A-Za-zÄÖÜäöüß])")


def full_name(apps, schema_editor):
    HomePage = apps.get_model("home", "HomePage")
    Revision = apps.get_model("wagtailcore", "Revision")
    ContentType = apps.get_model("contenttypes", "ContentType")

    for page in HomePage.objects.all():
        if page.hero_text and SHORT.search(page.hero_text):
            page.hero_text = SHORT.sub("Johanna Lackner", page.hero_text)
            page.save(update_fields=["hero_text"])

    content_type = ContentType.objects.filter(app_label="home", model="homepage").first()
    if not content_type:
        return
    for revision in Revision.objects.filter(base_content_type=content_type) | Revision.objects.filter(
        content_type=content_type
    ):
        text = (revision.content or {}).get("hero_text")
        if text and SHORT.search(text):
            revision.content["hero_text"] = SHORT.sub("Johanna Lackner", text)
            revision.save(update_fields=["content"])


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0007_default_instagram"),
        ("wagtailcore", "0094_alter_page_locale"),
    ]

    operations = [migrations.RunPython(full_name, migrations.RunPython.noop)]
