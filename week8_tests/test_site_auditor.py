

import sqlite3
import textwrap
import unittest
from unittest.mock import MagicMock, patch

from bs4 import BeautifulSoup

import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from site_auditor import (
    extract_meta,
    extract_links,
    is_same_domain,
    init_db,
    generate_report,
)



def soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")

class TestExtractMeta(unittest.TestCase):

    def test_all_fields_present(self):
        html = textwrap.dedent("""
            <html>
            <head>
                <title>  ABC Design – Home  </title>
                <meta name="description" content="Best web studio.">
                <meta name="keywords" content="web, design, karaganda">
            </head>
            </html>
        """)
        meta = extract_meta(soup(html))
        self.assertEqual(meta['title'], 'ABC Design – Home')
        self.assertEqual(meta['description'], 'Best web studio.')
        self.assertEqual(meta['keywords'], 'web, design, karaganda')

    def test_missing_tags_return_none(self):
        meta = extract_meta(soup('<html><head></head></html>'))
        self.assertIsNone(meta['title'])
        self.assertIsNone(meta['description'])
        self.assertIsNone(meta['keywords'])

    def test_empty_meta_content_returns_none(self):
        html = '<head><meta name="description" content=""></head>'
        meta = extract_meta(soup(html))
        self.assertIsNone(meta['description'])

class TestExtractLinks(unittest.TestCase):

    BASE = 'https://example.com'

    def _links(self, html):
        return extract_links(soup(html), self.BASE)

    def test_absolute_link_preserved(self):
        links = self._links('<a href="https://other.com/page">x</a>')
        self.assertIn('https://other.com/page', links)

    def test_relative_link_resolved(self):
        links = self._links('<a href="/about">About</a>')
        self.assertIn('https://example.com/about', links)

    def test_mailto_skipped(self):
        links = self._links('<a href="mailto:info@example.com">Email</a>')
        self.assertEqual(links, [])

    def test_fragment_only_skipped(self):
        links = self._links('<a href="#section">Jump</a>')
        self.assertEqual(links, [])

    def test_fragment_stripped_from_url(self):
        links = self._links('<a href="https://example.com/page#section">x</a>')
        self.assertIn('https://example.com/page', links)
        self.assertNotIn('https://example.com/page#section', links)

    def test_deduplication(self):
        html = '<a href="/a">1</a><a href="/a">2</a>'
        links = self._links(html)
        self.assertEqual(links.count('https://example.com/a'), 1)


class TestIsSameDomain(unittest.TestCase):

    def test_same_domain(self):
        self.assertTrue(is_same_domain('https://example.com/about', 'example.com'))

    def test_different_domain(self):
        self.assertFalse(is_same_domain('https://google.com', 'example.com'))

    def test_subdomain_is_different(self):
        # sub.example.com ≠ example.com (no cross-subdomain crawl)
        self.assertFalse(is_same_domain('https://sub.example.com/page', 'example.com'))



class TestInitDb(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()

    def _tables(self):
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return {r[0] for r in rows}

    def test_all_tables_exist(self):
        tables = self._tables()
        self.assertIn('audits', tables)
        self.assertIn('pages',  tables)
        self.assertIn('links',  tables)

    def test_can_insert_audit(self):
        self.conn.execute(
            "INSERT INTO audits (url, started_at) VALUES (?, ?)",
            ('https://example.com', '2025-01-01T00:00:00')
        )
        self.conn.commit()
        count = self.conn.execute("SELECT COUNT(*) FROM audits").fetchone()[0]
        self.assertEqual(count, 1)

    def test_init_db_is_idempotent(self):
        try:
            init_db(self.conn)
        except Exception as e:
            self.fail(f"init_db raised on second call: {e}")



class TestGenerateReport(unittest.TestCase):

    PAGES = [
        {'url': 'https://example.com/', 'status_code': 200, 'load_time': 0.5,
         'title': 'Home', 'description': 'Welcome', 'keywords': None},
        {'url': 'https://example.com/about', 'status_code': 200, 'load_time': 3.2,
         'title': None, 'description': None, 'keywords': None},   # missing title/desc + slow
    ]
    LINKS = [
        {'source': 'https://example.com/', 'target': 'https://example.com/about',
         'status_code': 200, 'is_broken': False},
        {'source': 'https://example.com/', 'target': 'https://example.com/missing',
         'status_code': 404, 'is_broken': True},
    ]

    def setUp(self):
        self.report = generate_report(
            'https://example.com', '2025-06-01T10:00:00',
            self.PAGES, self.LINKS
        )

    def test_report_contains_url(self):
        self.assertIn('https://example.com', self.report)

    def test_broken_links_count(self):
        self.assertIn('Broken links:        1', self.report)

    def test_slow_pages_flagged(self):
        self.assertIn('Slow pages', self.report)
        self.assertIn('https://example.com/about', self.report)

    def test_missing_title_flagged(self):
        self.assertIn('MISSING', self.report)

    def test_report_has_summary_section(self):
        self.assertIn('SUMMARY', self.report)

    def test_report_has_broken_links_section(self):
        self.assertIn('BROKEN LINKS', self.report)

if __name__ == '__main__':
    unittest.main(verbosity=2)
