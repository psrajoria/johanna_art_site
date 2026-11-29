"""Johanna's controls: homepage sections, look & feel, announcement bar, holiday mode, dashboard."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone, translation

from shop.models import ShopSettings
from shop.tests import ShopTestCase

from .models import HomePage, SiteSettings


class ControlsTestCase(ShopTestCase):
    def setUp(self):
        super().setUp()
        self.home = HomePage.objects.get(locale__language_code="en")
        self.site_settings = SiteSettings.for_site(self.home.get_site())
        self.shop = ShopSettings.for_site(self.home.get_site())

    def publish_sections(self, sections):
        self.home.sections = sections
        self.home.save_revision().publish()


class HomepageSectionTests(ControlsTestCase):
    def test_new_homepage_shows_every_section_with_standard_texts(self):
        response = self.client.get("/")
        for anchor in ("featured", "process", "shop", "commissions"):
            self.assertContains(response, f'id="{anchor}"')
        self.assertContains(response, "A sketchbook of places.")

    def test_german_page_uses_german_standard_texts(self):
        response = self.client.get("/de/")
        self.assertContains(response, "Ein Skizzenbuch voller Orte.")

    def test_sections_follow_her_order_titles_and_deletions(self):
        self.publish_sections([
            ("commissions", {"title": "Paint my street", "button_label": "Ask me"}),
            ("featured", {"title": "Hand-picked"}),
        ])
        html = self.client.get("/").content.decode()
        self.assertLess(html.index("Paint my street"), html.index("Hand-picked"))
        self.assertIn("Ask me", html)
        self.assertNotIn('id="shop"', html)
        self.assertNotIn('id="process"', html)

    def test_own_section_with_text(self):
        self.publish_sections([
            ("free", {"title": "Exhibition in May", "body": [("paragraph", "<p>Come and say hello.</p>")]}),
        ])
        response = self.client.get("/")
        self.assertContains(response, "Exhibition in May")
        self.assertContains(response, "Come and say hello.")

    def test_hero_buttons_and_places_strip(self):
        self.home.hero_button_label = "See the paintings"
        self.home.show_places_strip = False
        self.home.save_revision().publish()
        response = self.client.get("/")
        self.assertContains(response, "See the paintings")
        self.assertNotContains(response, 'class="marquee"')


class LookAndAnnouncementTests(ControlsTestCase):
    def test_default_look_and_fixed_look(self):
        self.site_settings.default_palette = "meadow"
        self.site_settings.default_mode = "dark"
        self.site_settings.visitors_can_change_look = False
        self.site_settings.save()
        response = self.client.get("/")
        self.assertContains(response, '|| "meadow"')
        self.assertContains(response, '|| "dark"')
        self.assertContains(response, "look-fixed")

    def test_site_name_and_footer_place(self):
        self.site_settings.site_name = "Studio Lackner"
        self.site_settings.footer_place = ""
        self.site_settings.save()
        response = self.client.get("/")
        self.assertContains(response, "Studio Lackner")
        self.assertNotContains(response, "· Braunschweig</p>")

    def test_announcement_respects_switch_language_and_dates(self):
        self.site_settings.announcement_on = True
        self.site_settings.announcement_text = "Studio holiday until 6 January"
        self.site_settings.announcement_text_de = "Atelierpause bis 6. Januar"
        self.site_settings.save()
        self.assertContains(self.client.get("/"), "Studio holiday until 6 January")
        self.assertContains(self.client.get("/de/"), "Atelierpause bis 6. Januar")

        self.site_settings.announcement_ends = timezone.now() - timedelta(minutes=1)
        self.site_settings.save()
        self.assertNotContains(self.client.get("/"), "Studio holiday")

        self.site_settings.announcement_ends = None
        self.site_settings.announcement_starts = timezone.now() + timedelta(days=1)
        self.site_settings.save()
        self.assertNotContains(self.client.get("/"), "Studio holiday")


class HolidayModeTests(ControlsTestCase):
    def setUp(self):
        super().setUp()
        self.shop.shop_paused = True
        self.shop.pause_message = "Back on 6 January!"
        self.shop.save()

    def test_buying_is_switched_off_but_browsing_works(self):
        page = self.client.get(self.artwork.url)
        self.assertContains(page, "Back on 6 January!")
        self.assertNotContains(page, "Add to cart")

        response = self.client.post(reverse("shop:cart_add", args=[self.print_a4.pk]), follow=True)
        self.assertContains(response, "Back on 6 January!")
        self.assertEqual(self.client.session.get("cart", {}), {})

    def test_checkout_is_closed(self):
        response = self.client.get(reverse("shop:checkout"))
        self.assertRedirects(response, reverse("shop:cart"))

    def test_german_message(self):
        translation.activate("de")
        self.assertIn("Pause", self.shop.pause_text())


class DashboardTests(ControlsTestCase):
    def test_welcome_panel_with_status_and_shortcuts(self):
        self.client.force_login(get_user_model().objects.create_superuser("jo", "j@example.com", "pw"))
        self.shop.shop_paused = True
        self.shop.save()
        response = self.client.get(reverse("wagtailadmin_home"))
        self.assertContains(response, "What would you like to do?")
        self.assertContains(response, "Add an artwork")
        self.assertContains(response, "Paused (holiday mode)")
        self.assertContains(response, "css/admin.css")

    def test_homepage_editor_has_tabs(self):
        self.client.force_login(get_user_model().objects.create_superuser("jo", "j@example.com", "pw"))
        response = self.client.get(reverse("wagtailadmin_pages:edit", args=[self.home.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sections")

    def test_settings_pages_open(self):
        self.client.force_login(get_user_model().objects.create_superuser("jo", "j@example.com", "pw"))
        for app, model in (("home", "sitesettings"), ("shop", "shopsettings")):
            response = self.client.get(reverse("wagtailsettings:edit", args=[app, model]), follow=True)
            self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Holiday mode")
