# -*- coding: utf-8 -*-
"""Test the canonical URL of pages that show MLS listings."""

from plone.app.testing import applyProfile
from plone.app.testing import IntegrationTesting
from plone.app.testing import PloneSandboxLayer
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.mls.listing.browser.interfaces import IListingDetails
from plone.mls.listing.browser.views import ListingCanonicalURL
from plone.mls.listing.testing import PLONE_MLS_LISTING_FIXTURE
from zope.annotation.interfaces import IAnnotations
from zope.interface import alsoProvides

import unittest


class ContentFixture(PloneSandboxLayer):
    """Folders and pages. plone.app.contenttypes' own test fixture imports
    plone.app.robotframework, which the standalone buildout doesn't have."""

    defaultBases = (PLONE_MLS_LISTING_FIXTURE, )

    def setUpZope(self, app, configurationContext):
        import plone.app.contenttypes
        self.loadZCML(package=plone.app.contenttypes)

    def setUpPloneSite(self, portal):
        applyProfile(portal, 'plone.app.contenttypes:default')


CANONICAL_TESTING = IntegrationTesting(
    bases=(ContentFixture(), ),
    name='PloneMLSListing:Canonical',
)


class DummyView(object):
    """Stands in for the published view."""


class TestListingCanonicalURL(unittest.TestCase):

    layer = CANONICAL_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.portal.invokeFactory('Folder', 'real-estate')
        self.folder = self.portal['real-estate']
        self.folder.invokeFactory('Document', 'recent-listings')
        self.page = self.folder['recent-listings']

    def canonical(self, url, view=None):
        """The canonical URL rendered for a visit to ``url``."""
        # plone_context_state memoizes per request; every visit is a new one.
        IAnnotations(self.request).clear()
        self.request['ACTUAL_URL'] = url
        viewlet = ListingCanonicalURL(
            self.page, self.request, view or DummyView(), None,
        )
        html = viewlet.render()
        return html.split('href="')[1].split('"')[0]

    def detail_view(self):
        view = DummyView()
        alsoProvides(view, IListingDetails)
        return view

    def test_collection_page(self):
        url = self.page.absolute_url()
        self.assertEqual(self.canonical(url), url)

    def test_default_page_is_represented_by_its_folder(self):
        self.folder.setDefaultPage('recent-listings')
        for url in (self.folder.absolute_url(), self.page.absolute_url()):
            self.assertEqual(self.canonical(url), self.folder.absolute_url())

    def test_listing_detail_is_its_own_canonical(self):
        url = self.page.absolute_url() + '/rs2600573'
        self.assertEqual(self.canonical(url, self.detail_view()), url)

    def test_listing_detail_under_a_default_page(self):
        # The folder does not traverse to listings, so the detail page keeps
        # the collection page's address.
        self.folder.setDefaultPage('recent-listings')
        url = self.page.absolute_url() + '/rs2600573'
        self.assertEqual(self.canonical(url, self.detail_view()), url)

    def test_other_view_names_are_not_canonical(self):
        url = self.page.absolute_url() + '/document_view'
        self.assertEqual(self.canonical(url), self.page.absolute_url())
