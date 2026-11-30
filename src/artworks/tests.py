from django.core.management import call_command
from django.test import TestCase

from shop.tests import make_artwork

from .models import ArtworkPage
from .places import layout, locate, outline_paths, projector


class PlacesTests(TestCase):
    def test_places_are_found_by_english_or_german_name(self):
        self.assertEqual(locate("Kraków"), locate("krakow"))
        self.assertEqual(locate("Lake Garda, Italy"), locate("Gardasee"))
        self.assertEqual(locate("Old town of Prague"), locate("Prague"))
        self.assertIsNone(locate("Nowhereville"))

    def test_layout_fits_the_sheet(self):
        points = [locate(p) for p in ("Lisbon", "Prague", "Venice", "Braunschweig")]
        for x, y in layout(points):
            self.assertTrue(0 < x < 1000 and 0 < y < 560)
        self.assertEqual(layout([(50, 10)]), [(500.0, 280.0)])

    def test_map_outlines_cover_the_places_and_skip_far_away_shapes(self):
        points = [locate(p) for p in ("Lisbon", "Prague", "Pollença")]
        land, water = outline_paths(projector(points))
        self.assertTrue(land and all(d.startswith("M") and d.endswith("Z") for d in land))
        self.assertLess(len(land), 9)  # Crete and the Black Sea are far off this sheet
        self.assertEqual(water, [])

    def test_neighbouring_cities_still_get_some_coastline(self):
        project = projector([locate("Prague"), locate("Vienna")])
        x1, _ = project(*locate("Prague"))
        x2, _ = project(*locate("Vienna"))
        self.assertLess(abs(x2 - x1), 400)


class ArtworkPageFeatureTests(TestCase):
    def setUp(self):
        from django.utils import translation

        translation.activate("en")

    @classmethod
    def setUpTestData(cls):
        call_command("seed_site", verbosity=0)
        cls.a = make_artwork("Rooftops", "rooftops")
        cls.b = make_artwork("Canal", "canal")
        ArtworkPage.objects.filter(pk=cls.a.pk).update(place="Prague", width_cm=30, height_cm=40)
        ArtworkPage.objects.filter(pk=cls.b.pk).update(place="Venice")

    def test_homepage_shows_the_sketchbook_map_and_gallery_place_filter(self):
        home = self.client.get("/")
        self.assertContains(home, 'id="map"')
        self.assertContains(home, "Prague")
        gallery = self.client.get(f"{self.a.get_parent().url}?place=Prague")
        self.assertContains(gallery, "Rooftops")
        self.assertNotContains(gallery, "Canal")

    def test_related_row_is_topped_up_from_other_topics(self):
        topics = [value for value, _ in ArtworkPage.CATEGORY_CHOICES]
        ArtworkPage.objects.filter(pk=self.a.pk).update(category=topics[0])
        ArtworkPage.objects.filter(pk=self.b.pk).update(category=topics[1])
        a = ArtworkPage.objects.get(pk=self.a.pk)
        self.assertEqual([p.pk for p in a.related_artworks()], [self.b.pk])

    def test_map_needs_two_known_places(self):
        ArtworkPage.objects.filter(pk=self.b.pk).update(place="Nowhereville")
        self.assertNotContains(self.client.get("/"), 'id="map"')

    def test_wall_preview_needs_a_size(self):
        self.assertContains(self.client.get(self.a.url), "data-wall-open")
        self.assertNotContains(self.client.get(self.b.url), "data-wall-open")


class LookingCloserTests(TestCase):
    """Blur-up placeholder, picture-to-page name and the magnifier hook on the artwork page."""

    @staticmethod
    def _image():
        from io import BytesIO

        from django.core.files.images import ImageFile
        from PIL import Image as PILImage
        from wagtail.images import get_image_model

        buf = BytesIO()
        PILImage.new("RGB", (400, 300), (180, 90, 60)).save(buf, "PNG")
        return get_image_model().objects.create(title="t", file=ImageFile(buf, name="t.png"))

    def test_placeholder_filter(self):
        from home.templatetags.site_tags import lqip

        uri = lqip(self._image())
        self.assertTrue(uri.startswith("data:image/webp;base64,"))
        self.assertLess(len(uri), 1000)
        self.assertEqual(lqip(None), "")

    def test_artwork_page_has_loupe_and_hints(self):
        from django.utils import translation

        translation.activate("en")
        call_command("seed_site", verbosity=0)
        art = make_artwork("Rooftops", "rooftops")
        ArtworkPage.objects.filter(pk=art.pk).update(main_image=self._image())
        html = self.client.get(art.url).content.decode()
        self.assertIn("data-loupe", html)
        self.assertIn("--lqip: url(data:image/webp", html)
        self.assertIn("Hold your finger on the painting", html)
