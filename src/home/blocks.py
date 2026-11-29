from django.utils.translation import gettext_lazy as _

import re

from wagtail import blocks
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.images.blocks import ImageChooserBlock


class ImageWithCaptionBlock(blocks.StructBlock):
    image = ImageChooserBlock()
    caption = blocks.CharBlock(required=False)
    wide = blocks.BooleanBlock(
        required=False,
        default=False,
        label=_("Show wide"),
        help_text=_("Stretch this image wider than the text column."),
    )

    class Meta:
        icon = "image"
        label = _("Image")
        template = "blocks/image_block.html"


YOUTUBE_ID = re.compile(r"(?:youtu\.be/|youtube\.com/(?:watch\?v=|embed/|shorts/))([\w-]{11})")


class VideoBlock(blocks.StructBlock):
    """A time-lapse or studio clip: an uploaded video file, or a YouTube link that only loads on click."""

    poster = ImageChooserBlock(label=_("Cover image"))
    video_file = DocumentChooserBlock(
        required=False,
        label=_("Video file (MP4)"),
        help_text=_("Upload an .mp4 under Documents and choose it here. Keep it short (under 50 MB)."),
    )
    youtube_url = blocks.URLBlock(
        required=False,
        label=_("or YouTube link"),
        help_text=_("Only used when no video file is chosen. Visitors only contact YouTube when they press play."),
    )
    caption = blocks.CharBlock(required=False)

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        match = YOUTUBE_ID.search(value.get("youtube_url") or "")
        context["youtube_id"] = match.group(1) if match else ""
        return context

    class Meta:
        icon = "media"
        label = _("Video")
        template = "blocks/video_block.html"


class QuoteBlock(blocks.StructBlock):
    text = blocks.TextBlock()
    attribution = blocks.CharBlock(required=False)

    class Meta:
        icon = "openquote"
        label = _("Quote")
        template = "blocks/quote_block.html"


class ButtonBlock(blocks.StructBlock):
    text = blocks.CharBlock()
    page = blocks.PageChooserBlock(required=False)
    url = blocks.URLBlock(
        required=False,
        help_text=_("Only used when no page is chosen above."),
    )

    class Meta:
        icon = "link"
        label = _("Button")
        template = "blocks/button_block.html"


class FAQItemBlock(blocks.StructBlock):
    question = blocks.CharBlock()
    answer = blocks.RichTextBlock(features=["bold", "italic", "link", "ul", "ol"])


class FAQBlock(blocks.StructBlock):
    title = blocks.CharBlock(required=False)
    items = blocks.ListBlock(FAQItemBlock())

    class Meta:
        icon = "help"
        label = _("Questions & answers")
        template = "blocks/faq_block.html"


class PriceRowBlock(blocks.StructBlock):
    label = blocks.CharBlock(help_text=_("e.g. A5 sketch, A4 watercolour"))
    price = blocks.CharBlock(help_text=_("e.g. from 60 €"))
    note = blocks.CharBlock(required=False)


class PriceListBlock(blocks.StructBlock):
    title = blocks.CharBlock(required=False)
    rows = blocks.ListBlock(PriceRowBlock())

    class Meta:
        icon = "list-ul"
        label = _("Price list")
        template = "blocks/price_list_block.html"


class ProcessStepBlock(blocks.StructBlock):
    title = blocks.CharBlock()
    text = blocks.TextBlock()


class StepsBlock(blocks.StructBlock):
    title = blocks.CharBlock(required=False)
    steps = blocks.ListBlock(ProcessStepBlock())

    class Meta:
        icon = "order"
        label = _("Numbered steps")
        template = "blocks/steps_block.html"


def body_blocks():
    """Content blocks shared by generic pages and blog posts."""
    return [
        ("heading", blocks.CharBlock(
            icon="title", label=_("Heading"), template="blocks/heading_block.html"
        )),
        ("paragraph", blocks.RichTextBlock(
            icon="pilcrow",
            label=_("Text"),
            features=[
                "h3", "h4", "bold", "italic", "link", "ul", "ol", "hr", "blockquote",
            ],
        )),
        ("image", ImageWithCaptionBlock()),
        ("quote", QuoteBlock()),
        ("button", ButtonBlock()),
        ("video", VideoBlock()),
    ]


def page_blocks():
    return body_blocks() + [
        ("faq", FAQBlock()),
        ("price_list", PriceListBlock()),
        ("steps", StepsBlock()),
    ]


# --- Homepage sections ----------------------------------------------------------
# Each homepage section is a block: Johanna can drag them into any order, delete one
# to hide it, and change every heading. Empty fields show the built-in text, already
# translated on the German page.

EMPTY = "Leave empty for the standard text."
SHORT_TEXT = ["bold", "italic", "link"]


class SectionBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(required=False, label="Small label above the heading", help_text=EMPTY)
    title = blocks.CharBlock(required=False, label="Heading", help_text=EMPTY)


class FeaturedSection(SectionBlock):
    text = blocks.RichTextBlock(required=False, features=SHORT_TEXT, help_text=EMPTY)
    how_many = blocks.ChoiceBlock(
        choices=[("3", "3"), ("6", "6")], default="3", label="How many artworks",
        help_text="Tick 'Featured' on an artwork to show it here. The newest featured ones come first.",
    )
    button_label = blocks.CharBlock(required=False, label="Button text", help_text=EMPTY)

    class Meta:
        icon = "pick"
        label = "Featured artworks"
        label_format = "{title}"


class ProcessSection(SectionBlock):
    text = blocks.RichTextBlock(required=False, features=SHORT_TEXT, help_text=EMPTY)
    image = ImageChooserBlock(required=False, help_text="A photo of your desk, hands or paints. Without one, your tagline is shown.")
    image_side = blocks.ChoiceBlock(choices=[("left", "Left"), ("right", "Right")], default="left", label="Photo on the")

    class Meta:
        icon = "image"
        label = "Process (photo + text)"
        label_format = "{title}"


class MapSection(SectionBlock):
    class Meta:
        icon = "site"
        label = "Sketchbook map"
        label_format = "{title}"
        help_text = "Shows a pin for every place you have painted (set 'Place' on each artwork). Needs at least two places."


class ShopSection(SectionBlock):
    text = blocks.RichTextBlock(required=False, features=SHORT_TEXT, help_text=EMPTY)
    show_tiles = blocks.BooleanBlock(required=False, default=True, label="Show the three tiles (originals, prints, downloads)")

    class Meta:
        icon = "tag"
        label = "Shop"
        label_format = "{title}"


class LatestSection(SectionBlock):
    how_many = blocks.IntegerBlock(min_value=2, max_value=8, default=4, label="How many artworks")

    class Meta:
        icon = "time"
        label = "Newest artworks"
        label_format = "{title}"


class KindWordsSection(SectionBlock):
    class Meta:
        icon = "openquote"
        label = "Kind words (reviews)"
        label_format = "{title}"
        help_text = "Shows up to three published reviews from Shop, Kind words."


class BlogSection(SectionBlock):
    button_label = blocks.CharBlock(required=False, label="Button text", help_text=EMPTY)

    class Meta:
        icon = "doc-full"
        label = "Latest blog posts"
        label_format = "{title}"


class InstagramSection(SectionBlock):
    text = blocks.CharBlock(required=False, help_text=EMPTY)

    class Meta:
        icon = "image"
        label = "Instagram"
        label_format = "{title}"
        help_text = "Pick posts on the 'Instagram picks' tab, or connect Instagram in Site settings."


class CommissionSection(SectionBlock):
    text = blocks.RichTextBlock(required=False, features=SHORT_TEXT, help_text=EMPTY)
    button_label = blocks.CharBlock(required=False, label="Button text", help_text=EMPTY)

    class Meta:
        icon = "mail"
        label = "Commissions invitation"
        label_format = "{title}"


class FreeSection(blocks.StructBlock):
    eyebrow = blocks.CharBlock(required=False, label="Small label above the heading")
    title = blocks.CharBlock(required=False, label="Heading")
    body = blocks.StreamBlock(page_blocks(), required=False, label="Content")
    centred = blocks.BooleanBlock(required=False, default=False, label="Centre the heading")
    tinted = blocks.BooleanBlock(required=False, default=False, label="Soft coloured background")

    class Meta:
        icon = "pilcrow"
        label = "Your own section (text, images, video …)"
        label_format = "{title}"


def homepage_sections():
    return [
        ("featured", FeaturedSection()),
        ("process", ProcessSection()),
        ("map", MapSection()),
        ("shop", ShopSection()),
        ("latest", LatestSection()),
        ("kind_words", KindWordsSection()),
        ("blog", BlogSection()),
        ("instagram", InstagramSection()),
        ("commissions", CommissionSection()),
        ("free", FreeSection()),
    ]


# Every built-in section once, in the original order (used for new homepages).
DEFAULT_SECTIONS = [
    ("featured", {}), ("process", {}), ("map", {}), ("shop", {}), ("latest", {}),
    ("kind_words", {}), ("blog", {}), ("instagram", {}), ("commissions", {}),
]
