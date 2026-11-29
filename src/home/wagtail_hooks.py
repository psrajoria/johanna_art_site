"""Johanna's admin: her colours and logo, and a welcome panel with one-click shortcuts."""

from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html

from wagtail import hooks
from wagtail.admin.ui.components import Component
from wagtail.models import Locale, Site


@hooks.register("insert_global_admin_css")
def studio_admin_css():
    return format_html('<link rel="stylesheet" href="{}">', static("css/admin.css"))


def _url(name, *args):
    try:
        return reverse(name, args=args)
    except NoReverseMatch:
        return ""


class WelcomePanel(Component):
    """Top of the dashboard: what the site is doing right now, and shortcuts to everyday jobs."""

    order = 10

    def __init__(self, request):
        self.request = request

    def render_html(self, parent_context=None):
        from artworks.models import ArtworkIndexPage
        from blog.models import BlogIndexPage
        from shop.models import ShopSettings

        from .models import HomePage, SiteSettings

        site = Site.objects.filter(is_default_site=True).first()
        site_settings = SiteSettings.for_site(site) if site else None
        shop = ShopSettings.for_site(site) if site else None
        en = Locale.get_default()
        home = HomePage.objects.filter(locale=en).first()
        gallery = ArtworkIndexPage.objects.filter(locale=en).first()
        blog = BlogIndexPage.objects.filter(locale=en).first()
        site_url = _url("wagtailsettings:edit", "home", "sitesettings")
        shop_url = _url("wagtailsettings:edit", "shop", "shopsettings")

        status = []
        if shop:
            status.append({
                "label": "Shop",
                "value": "Paused (holiday mode)" if shop.shop_paused else "Open",
                "tone": "warn" if shop.shop_paused else "ok",
                "url": shop_url,
                "action": "Open the shop again" if shop.shop_paused else "Pause for a holiday",
            })
        if site_settings:
            live = site_settings.announcement_live
            status.append({
                "label": "Announcement bar",
                "value": "Showing" if live else ("Switched on, waiting for its start date" if site_settings.announcement_on else "Off"),
                "tone": "ok" if live else "muted",
                "url": site_url,
                "action": "Change it" if site_settings.announcement_on else "Add a message",
            })
            status.append({
                "label": "Look",
                "value": "%s · %s%s" % (
                    site_settings.get_default_palette_display().split(" —")[0],
                    site_settings.get_default_mode_display().replace("Follow the visitor's device", "Auto light/dark"),
                    "" if site_settings.visitors_can_change_look else " · fixed",
                ),
                "tone": "muted",
                "url": site_url,
                "action": "Change the look",
            })

        actions = [
            {"icon": "plus", "label": "Add an artwork", "hint": "Photo, story, prices",
             "url": _url("wagtailadmin_pages:add_subpage", gallery.pk) if gallery else ""},
            {"icon": "edit", "label": "Write a blog post", "hint": "News, process, travels",
             "url": _url("wagtailadmin_pages:add_subpage", blog.pk) if blog else ""},
            {"icon": "home", "label": "Edit the homepage", "hint": "Texts, sections, order",
             "url": _url("wagtailadmin_pages:edit", home.pk) if home else ""},
            {"icon": "form", "label": "Orders", "hint": "Mark paid, ship, invoices",
             "url": _url("wagtailsnippets_shop_order:list")},
            {"icon": "mail", "label": "Messages & commissions", "hint": "Reply, quote, progress",
             "url": _url("wagtailsnippets_contact_inquiry:list")},
            {"icon": "tag", "label": "Discount codes", "hint": "Sales and gift cards",
             "url": _url("wagtailsnippets_shop_discountcode:list")},
            {"icon": "image", "label": "Photos", "hint": "Upload and organise",
             "url": _url("wagtailimages:index")},
            {"icon": "view", "label": "Insights", "hint": "Visits and favourites",
             "url": _url("insights")},
            {"icon": "cog", "label": "Site settings", "hint": "Name, look, announcement",
             "url": site_url},
            {"icon": "cog", "label": "Shop settings", "hint": "Payment, tax, holiday mode",
             "url": shop_url},
        ]
        return render_to_string(
            "home/admin/welcome_panel.html",
            {
                "status": status,
                "actions": [a for a in actions if a["url"]],
                "site_url": home.url if home else "/",
            },
            request=self.request,
        )


@hooks.register("construct_homepage_panels")
def add_welcome_panel(request, panels):
    panels.insert(0, WelcomePanel(request))
