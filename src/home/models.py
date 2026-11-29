from django.db import models

from modelcluster.fields import ParentalKey
from wagtail.admin.panels import (
    FieldPanel,
    FieldRowPanel,
    InlinePanel,
    MultiFieldPanel,
    ObjectList,
    TabbedInterface,
)
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable, Page

from .blocks import DEFAULT_SECTIONS, homepage_sections, page_blocks


class HomePage(Page):
    """
    Homepage for Johanna's art portfolio.
    Shows editable intro text and real featured artworks.
    """

    hero_eyebrow = models.CharField(
        max_length=120,
        blank=True,
        default="Watercolour painting & sketching",
    )

    hero_title = models.CharField(
        max_length=160,
        blank=True,
        default="Places, memories, and imperfect",
    )

    hero_highlight = models.CharField(
        max_length=80,
        blank=True,
        default="layers.",
    )

    hero_text = RichTextField(
        blank=True,
        default=(
            "Travel-inspired watercolour sketches by Johanna Lackner — quiet streets, "
            "soft landscapes, architecture, and small moments captured through "
            "pencil, colour, and practice."
        ),
    )

    hero_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=(
            "Optional. Leave empty to show your first featured artwork "
            "(or the newest one)."
        ),
    )

    hero_button_label = models.CharField(
        "First button text", max_length=60, blank=True,
        help_text="Leave empty for 'Explore the gallery'. It opens the gallery.",
    )
    hero_button2_label = models.CharField(
        "Second button text", max_length=60, blank=True,
        help_text="Leave empty for 'Commission a memory'. It opens the commission form.",
    )
    show_places_strip = models.BooleanField(
        "Show the moving strip of places",
        default=True,
        help_text="The line of place names under the hero, taken from your artworks.",
    )

    sections = StreamField(
        homepage_sections(),
        blank=True,
        default=DEFAULT_SECTIONS,
        block_counts={name: {"max_num": 1} for name, _ in DEFAULT_SECTIONS},
        collapsed=True,
        help_text=(
            "Everything below the hero. Click a section to open it, drag the dots to change the order, "
            "use the bin to hide one, or press + to add your own section with text, photos or a video. "
            "Fields left empty show the standard text, already translated on the German page."
        ),
    )

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("hero_eyebrow"),
                FieldPanel("hero_title"),
                FieldPanel("hero_highlight"),
                FieldPanel("hero_text"),
                FieldPanel("hero_image"),
                FieldRowPanel([FieldPanel("hero_button_label"), FieldPanel("hero_button2_label")]),
                FieldPanel("show_places_strip"),
            ],
            heading="Top of the page (hero)",
        ),
    ]
    sections_panels = [FieldPanel("sections")]
    instagram_panels = [
        MultiFieldPanel(
            [
                InlinePanel("instagram_posts", label="Instagram post", max_num=9),
            ],
            heading="Instagram strip: pick your favourite posts",
            help_text=(
                "Add a photo from a post and paste the link of that post. "
                "If Instagram is connected in Settings, Site settings, the newest posts "
                "appear here automatically and this list is not needed."
            ),
        ),
    ]

    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Top of page"),
            ObjectList(sections_panels, heading="Sections"),
            ObjectList(instagram_panels, heading="Instagram picks"),
            ObjectList(Page.promote_panels, heading="Promote"),
            ObjectList(Page.settings_panels, heading="Settings"),
        ]
    )

    def sketch_map(self, artworks, gallery_page):
        """Pins for the 'where the sketchbook has been' map (None when fewer than two places are known)."""
        from urllib.parse import quote

        from artworks.places import locate, outline_paths, projector

        places = {}
        for art in artworks.exclude(place="").order_by("year", "first_published_at"):
            coords = locate(art.place)
            if not coords:
                continue
            key = art.place.strip().lower()
            entry = places.setdefault(
                key, {"place": art.place.strip(), "coords": coords, "count": 0, "colour": "", "url": art.url}
            )
            entry["count"] += 1
            if not entry["colour"] and art.palette_list:
                entry["colour"] = art.palette_list[0]
        pins = list(places.values())
        if len(pins) < 2:
            return None
        width, height = 1000.0, 560.0
        project = projector([p["coords"] for p in pins], width, height)
        for pin in pins:
            x, y = project(*pin["coords"])
            pin["x"], pin["y"] = round(x, 1), round(y, 1)
            pin["left"], pin["top"] = round(x / width * 100, 2), round(y / height * 100, 2)
            pin["colour"] = pin["colour"] or "#c4553b"
            if gallery_page:
                pin["url"] = f"{gallery_page.url}?place={quote(pin['place'])}"
            # labels near the right edge read leftwards so they never run off the sheet
            pin["edge"] = x > width * 0.82
        # keep neighbouring labels from covering each other: flip one of them to the left
        for i, pin in enumerate(pins):
            pin["flip"] = any(
                abs(pin["x"] - other["x"]) < 120 and abs(pin["y"] - other["y"]) < 28 and not other["flip"]
                for other in pins[:i]
            ) or pin["edge"]
        land, water = outline_paths(project, width, height)
        return {
            "pins": pins,
            "land": land,
            "water": water,
            "width": int(width),
            "height": int(height),
        }

    def instagram_tiles(self):
        """Posts for the homepage strip: automatic ones if connected, else her manual picks."""
        tiles = []
        for post in InstagramPost.objects.all()[:9]:
            if post.image:
                tiles.append({"link": post.permalink, "caption": post.caption, "url": post.image.url})
        if tiles:
            return tiles
        for item in self.instagram_posts.all():
            if not item.image_id:
                continue
            rendition = item.image.get_rendition("fill-480x480|format-webp")
            tiles.append({"link": item.link, "caption": item.caption, "url": rendition.url})
        return tiles

    def get_context(self, request):
        context = super().get_context(request)

        # Import here to avoid circular imports during Django startup.
        from artworks.models import ArtworkIndexPage, ArtworkPage
        from blog.models import BlogIndexPage, BlogPostPage

        artworks = ArtworkPage.objects.live().public().filter(locale=self.locale)

        featured_artworks = list(
            artworks.filter(featured=True).order_by("-first_published_at")[:6]
        )
        latest_artworks = list(artworks.order_by("-first_published_at")[:8])

        hero_artwork = None
        if featured_artworks:
            hero_artwork = featured_artworks[0]
        elif latest_artworks:
            hero_artwork = latest_artworks[0]

        places = []
        for place in artworks.exclude(place="").values_list("place", flat=True):
            if place not in places:
                places.append(place)

        context["gallery_page"] = ArtworkIndexPage.objects.live().child_of(self).first()
        context["blog_page"] = BlogIndexPage.objects.live().child_of(self).first()
        context["featured_artworks"] = featured_artworks
        context["latest_artworks"] = latest_artworks
        context["hero_artwork"] = hero_artwork
        context["places"] = places[:14]
        context["instagram_tiles"] = self.instagram_tiles()
        context["sketch_map"] = self.sketch_map(artworks, context["gallery_page"])
        from shop.models import Testimonial

        language = request.LANGUAGE_CODE if hasattr(request, "LANGUAGE_CODE") else "en"
        context["testimonials"] = [
            {"t": t, "text": t.text_for(language)}
            for t in Testimonial.objects.filter(published=True)[:3]
        ]
        context["latest_posts"] = list(
            BlogPostPage.objects.live().public().filter(locale=self.locale)
            .order_by("-date")[:3]
        )

        return context


class HomePageInstagramPost(Orderable):
    """A post she picked by hand for the homepage Instagram strip."""

    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="instagram_posts")
    image = models.ForeignKey(
        "wagtailimages.Image",
        on_delete=models.CASCADE,
        related_name="+",
        help_text="The photo from the post (use your original file).",
    )
    link = models.URLField(
        "Post link",
        blank=True,
        help_text="Optional. Open the post on Instagram, copy the address and paste it here.",
    )
    caption = models.CharField(max_length=160, blank=True)

    panels = [FieldPanel("image"), FieldPanel("link"), FieldPanel("caption")]


class InstagramPost(models.Model):
    """Fetched automatically from Instagram (see manage.py fetch_instagram)."""

    instagram_id = models.CharField(max_length=40, unique=True)
    permalink = models.URLField()
    caption = models.CharField(max_length=160, blank=True)
    image = models.ImageField(upload_to="instagram/")
    posted_at = models.DateTimeField()

    class Meta:
        ordering = ["-posted_at"]


class StandardPage(Page):
    """
    A flexible page for About, legal pages, the commission guide, and anything
    else made of headings, text, images, quotes, buttons, FAQs and price lists.
    """

    intro = models.TextField(
        blank=True,
        help_text="Optional short introduction shown under the title.",
    )

    body = StreamField(page_blocks(), blank=True)

    hero_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Optional image shown next to the title.",
    )

    show_in_footer = models.BooleanField(
        default=False,
        help_text="Show a link to this page in the footer (good for legal pages).",
    )

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("hero_image"),
        FieldPanel("body"),
    ]

    promote_panels = Page.promote_panels + [FieldPanel("show_in_footer")]

    parent_page_types = ["home.HomePage", "home.StandardPage"]


@register_setting(icon="cog")
class SiteSettings(BaseSiteSetting):
    """Site-wide texts and links: the footer, contact details, social links."""

    site_name = models.CharField(
        "Name shown on the site", max_length=80, default="Johanna Lackner",
        help_text="In the header, footer, browser tab and when pages are shared.",
    )
    footer_place = models.CharField(
        "Place in the copyright line", max_length=80, blank=True, default="Braunschweig",
        help_text="Shown as '© 2026 Johanna Lackner · Braunschweig'. Leave empty to hide.",
    )
    tagline = models.CharField(max_length=160, default="Just Keep Layering")
    tagline_de = models.CharField(
        "Tagline (German)", max_length=160, blank=True, default="Just Keep Layering"
    )

    footer_text = models.CharField(
        max_length=240,
        default="Watercolour painting and sketching inspired by travelling.",
    )
    footer_text_de = models.CharField(
        "Footer text (German)",
        max_length=240,
        blank=True,
        default="Aquarelle und Skizzen, inspiriert vom Reisen.",
    )

    contact_email = models.EmailField(
        blank=True,
        help_text="Shown in the footer and on the contact page.",
    )

    instagram_url = models.URLField(
        blank=True,
        default="https://www.instagram.com/from.j2l/",
        help_text="Her Instagram profile. Shown in the footer and on the homepage.",
    )
    instagram_access_token = models.CharField(
        max_length=400,
        blank=True,
        help_text=(
            "Optional, for showing new Instagram posts automatically. Needs a Creator or "
            "Business Instagram account; ask your site helper for the short setup."
        ),
    )
    pinterest_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    meta_description = models.TextField(
        "Description for Google", max_length=300, blank=True,
        help_text=(
            "One or two sentences shown under your site name in search results, for pages "
            "without their own description. Leave empty for the standard text."
        ),
    )
    meta_description_de = models.TextField("Description for Google (German)", max_length=300, blank=True)
    show_newsletter_form = models.BooleanField(
        "Show the newsletter sign-up in the footer", default=True,
    )

    # Look & feel
    MODE_CHOICES = [("auto", "Follow the visitor's device"), ("light", "Light"), ("dark", "Dark")]
    PALETTE_CHOICES = [
        ("atelier", "Atelier — terracotta & ochre"),
        ("meadow", "Meadow — greens"),
        ("harbour", "Harbour — blues"),
        ("blossom", "Blossom — pinks"),
        ("dusk", "Dusk — plum & gold"),
    ]
    default_mode = models.CharField(
        "Light or dark", max_length=10, choices=MODE_CHOICES, default="auto",
        help_text="How the site looks for a new visitor.",
    )
    default_palette = models.CharField(
        "Colour palette", max_length=20, choices=PALETTE_CHOICES, default="atelier",
        help_text="Tip: open any page with ?palette=meadow (or harbour, blossom, dusk) to preview it first.",
    )
    visitors_can_change_look = models.BooleanField(
        "Let visitors change the look",
        default=True,
        help_text="Shows the sun/moon button and the palette picker in the header. Untick to always use your choice above.",
    )

    # Announcement bar
    STYLE_CHOICES = [("info", "Calm (paper)"), ("highlight", "Highlight (terracotta)"), ("holiday", "Holiday (sage green)")]
    announcement_on = models.BooleanField("Show the announcement bar", default=False)
    announcement_text = models.CharField(
        "Message", max_length=200, blank=True,
        help_text="E.g. 'New autumn prints are here' or 'Studio holiday until 6 January — orders ship after that.'",
    )
    announcement_text_de = models.CharField("Message (German)", max_length=200, blank=True)
    announcement_link = models.CharField(
        "Link", max_length=300, blank=True,
        help_text="Optional. A full web address, or a path on this site such as /gallery/.",
    )
    announcement_link_label = models.CharField("Link text", max_length=60, blank=True, help_text="E.g. 'Have a look'.")
    announcement_link_label_de = models.CharField("Link text (German)", max_length=60, blank=True)
    announcement_style = models.CharField("Colour", max_length=20, choices=STYLE_CHOICES, default="info")
    announcement_starts = models.DateTimeField(
        "Show from", null=True, blank=True, help_text="Optional. Leave empty to show it straight away.",
    )
    announcement_ends = models.DateTimeField(
        "Hide after", null=True, blank=True, help_text="Optional. It disappears by itself after this moment.",
    )

    default_share_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Preview image when a page without its own image is shared.",
    )

    analytics_snippet = models.TextField(
        blank=True,
        help_text=(
            "Optional. Paste a cookieless analytics script (e.g. Plausible). "
            "Leave empty for none. Do not paste anything that sets cookies "
            "without adding a cookie banner first."
        ),
    )

    texts_panels = [
        MultiFieldPanel(
            [FieldPanel("site_name"), FieldPanel("tagline"), FieldPanel("tagline_de")],
            heading="Name and tagline",
        ),
        MultiFieldPanel(
            [
                FieldPanel("footer_text"),
                FieldPanel("footer_text_de"),
                FieldPanel("footer_place"),
                FieldPanel("show_newsletter_form"),
            ],
            heading="Footer",
        ),
        FieldPanel("contact_email"),
    ]
    look_panels = [
        MultiFieldPanel(
            [FieldPanel("default_mode"), FieldPanel("default_palette"), FieldPanel("visitors_can_change_look")],
            heading="How the site looks",
        ),
    ]
    announcement_panels = [
        MultiFieldPanel(
            [
                FieldPanel("announcement_on"),
                FieldPanel("announcement_text"),
                FieldPanel("announcement_text_de"),
                FieldRowPanel([FieldPanel("announcement_link_label"), FieldPanel("announcement_link_label_de")]),
                FieldPanel("announcement_link"),
                FieldPanel("announcement_style"),
                FieldRowPanel([FieldPanel("announcement_starts"), FieldPanel("announcement_ends")]),
            ],
            heading="A thin bar at the very top of every page",
        ),
    ]
    social_panels = [
        MultiFieldPanel(
            [
                FieldPanel("instagram_url"),
                FieldPanel("instagram_access_token"),
                FieldPanel("pinterest_url"),
                FieldPanel("facebook_url"),
                FieldPanel("youtube_url"),
            ],
            heading="Social links",
        ),
        MultiFieldPanel(
            [FieldPanel("meta_description"), FieldPanel("meta_description_de"), FieldPanel("default_share_image")],
            heading="Google and sharing",
        ),
    ]
    advanced_panels = [FieldPanel("analytics_snippet")]

    edit_handler = TabbedInterface(
        [
            ObjectList(texts_panels, heading="Name & texts"),
            ObjectList(look_panels, heading="Look & feel"),
            ObjectList(announcement_panels, heading="Announcement"),
            ObjectList(social_panels, heading="Social & Google"),
            ObjectList(advanced_panels, heading="Advanced"),
        ]
    )

    @property
    def announcement_live(self):
        """True while the bar is switched on, has a message and is inside its optional dates."""
        from django.utils import timezone

        if not (self.announcement_on and (self.announcement_text or self.announcement_text_de)):
            return False
        now = timezone.now()
        if self.announcement_starts and now < self.announcement_starts:
            return False
        if self.announcement_ends and now > self.announcement_ends:
            return False
        return True

    @property
    def announcement_key(self):
        """Changes whenever the message changes, so a visitor who closed the old one sees the new one."""
        import hashlib

        text = f"{self.announcement_text}|{self.announcement_text_de}|{self.announcement_link}"
        return hashlib.sha1(text.encode()).hexdigest()[:10]

    @property
    def instagram_handle(self):
        parts = [p for p in self.instagram_url.split("/") if p]
        return "@" + parts[-1] if parts and "instagram.com" in self.instagram_url else ""

    class Meta:
        verbose_name = "Site settings"
