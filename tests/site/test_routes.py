"""Route and metadata contract for the actual static landing page."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
STUDIO = "https://cherry-ravewear-studio.vercel.app/"
GROVE = "https://cherry-portfolio-steel.vercel.app/"
COMMERCE_SOURCE = "https://github.com/cyber-lazer-mermicorn/mermicorn-commerce-ai"


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()
        self.meta = {}
        self.canonical = None
        self.anchor = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.anchor = [a["href"], ""]
            self.links.append(self.anchor)
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        elif tag == "meta":
            self.meta[a.get("name") or a.get("property")] = a.get("content")

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1] += data


class Routes(unittest.TestCase):
    def setUp(self):
        self.page = Page((ROOT / "index.html").read_text(encoding="utf-8"))

    def test_grove_navigation_and_internal_anchors(self):
        links = dict(self.page.links)
        self.assertIn(GROVE, links)
        self.assertIn("#top", links)
        for href in links:
            if href.startswith("#"):
                self.assertIn(href[1:], self.page.ids)

    def test_commerce_points_to_labeled_source(self):
        self.assertIn(COMMERCE_SOURCE, dict(self.page.links))
        self.assertIn("source", dict(self.page.links)[COMMERCE_SOURCE].lower())

    def test_active_canonical_and_og_url_match(self):
        self.assertEqual(self.page.canonical, STUDIO)
        self.assertEqual(self.page.meta["og:url"], STUDIO)
        # No social preview image is shipped; don't advertise a broken one.
        self.assertNotIn("og:image", self.page.meta)
        self.assertEqual(self.page.meta["twitter:card"], "summary")

    def test_sitemap_and_robots_match_canonical(self):
        locs = [n.text for n in ET.parse(ROOT / "sitemap.xml").getroot()
                .iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(locs, [STUDIO])
        self.assertIn("Sitemap: " + STUDIO + "sitemap.xml",
                      (ROOT / "robots.txt").read_text(encoding="utf-8"))

    def test_inactive_custom_domain_not_exposed_in_links(self):
        for href, _ in self.page.links:
            self.assertNotIn("lazermermicorn.com", href)


if __name__ == "__main__":
    unittest.main()
