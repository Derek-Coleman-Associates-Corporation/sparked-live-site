"""Regression checks for market boundaries, working routes and contact safety."""
import json
import re
import unittest
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote
from test_launch_gating import build, HERE

SLUGS = ['', 'creators', 'api', 'apply', 'managers', 'invitation-code', 'privacy', 'terms',
         'international', 'shop', 'uk', 'brazil', 'mexico']
PAGES = [(slug + '/' if slug else '') + 'index.html' for slug in SLUGS]
STATIC_JSON = ['api/openapi.json']


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.nodes = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class InterestFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages, _ = build(pages_to_read=PAGES, NETWORK_STATUS='live',
                             BACKSTAGE_APPROVAL='test approval', APPLY_LINK='')

    def test_us_application_and_international_boundaries(self):
        self.assertEqual(len(self.pages), 13)
        home = self.pages['index.html']
        self.assertIn('href="/api/">Explore Challenge API', home)
        self.assertIn('href="/apply/">Apply to join', home)
        self.assertIn('TikTok', self.pages['api/index.html'])
        self.assertIn('Kick.com', self.pages['api/index.html'])
        self.assertNotIn('mailto:tiktok@dcassociatesgroup.com?subject=Creator', home)
        self.assertIn('href="https://www.tiktok.com/t/ZTAynpxHM/"', self.pages['apply/index.html'])
        for market in ['uk', 'brazil', 'mexico', 'shop', 'international']:
            source = self.pages[market + '/index.html']
            self.assertNotIn('operating as a TikTok LIVE Creator Network partner', source)
            self.assertNotIn('https://www.tiktok.com/t/ZTAynpxHM/', source)

    def test_creator_page_is_reachable_and_states_the_facts(self):
        for name, source in self.pages.items():
            self.assertIn('href="/creators/"', source, name)
        home = self.pages['index.html']
        self.assertIn('Are you a LIVE creator?', home)
        creators = self.pages['creators/index.html']
        self.assertIn('href="https://www.tiktok.com/t/ZTAynpxHM/" target="_blank" rel="noopener noreferrer">Apply to join</a>', creators)
        self.assertNotIn('href="https://www.tiktok.com/@sparkedlive">Apply to join', creators)
        self.assertIn('0% network cut', creators)
        self.assertIn('No joining fee', creators)
        # The benefits pitch, with what TikTok controls stated as TikTok's call.
        for benefit in ['Zero-cut earnings', 'Account protection', 'Computer streaming setup',
                        'PK battles and matchmaking', '1-on-1 growth coaching',
                        'Outcomes are TikTok’s call', 'TikTok decides who gets a key']:
            self.assertIn(benefit, creators)
        self.assertIn('PK battle matchups and 1-on-1 coaching', home)
        # The three facts this site has had wrong before (see creators_body).
        self.assertIn('First 15 days:', creators)
        self.assertIn('about 8 days a month', creators)
        self.assertIn('about 20 hours in total', creators)
        self.assertIn('TikTok takes its own share', creators)
        lowered = creators.lower()
        for stale in ['any time', '7+ valid', '15+ total', '100% of your diamonds',
                      'guaranteed unban', 'incentive pool']:
            self.assertNotIn(stale, lowered)
        # US LIVE /creators/ "Apply to join" CTAs go directly to TikTok's official
        # US LIVE application link while US is the only live region (see BACKLOG.md
        # to restore multi-region /apply/ routing once UK/MX/BR regions launch).
        self.assertEqual(creators.count('href="https://www.tiktok.com/t/ZTAynpxHM/"'), 3)
        # No percentage but Sparked's own 0%: what TikTok pays networks is confidential.
        body = creators.split('<main', 1)[1].split('</main>', 1)[0]
        self.assertEqual(set(re.findall(r'(\d+)\s?%(?![0-9A-Fa-f]{2})', body)), {'0'})

    def test_challenge_api_is_described_as_in_design(self):
        # Nothing serves the Challenge Management API yet (no DNS record for
        # api.sparkedlive.com, no backend, no keys, no TikTok or Kick.com
        # integration: checked 2026-12-10). Remove these checks only together
        # with evidence that a public endpoint exists.
        home = self.pages['index.html']
        api = self.pages['api/index.html']
        for name, source in (('home', home), ('api', api)):
            self.assertIn('in design', source, name)
            self.assertIn('not yet available', source, name)
        self.assertIn('no TikTok or Kick.com integration exists today', home)
        self.assertIn('Status: in design, not yet available.', api)
        self.assertIn('No API keys are issued and there is no sandbox.', api)
        self.assertIn('has no integration with TikTok or Kick.com today', api)
        self.assertIn('Planned REST endpoints (draft)', api)
        built, _ = build(pages_to_read=STATIC_JSON)
        spec_text = built['api/openapi.json']
        offers = ['Request API key', 'Request API access', 'Request developer access',
                  'sk_live', 'v1 Preview', 'sandbox credentials', 'authorized integrations',
                  'OAuth-scoped', 'Developer Platform', 'engineering team']
        for name, source in list(self.pages.items()) + [('openapi.json', spec_text)]:
            for offer in offers:
                self.assertNotIn(offer, source, (name, offer))
        spec = json.loads(spec_text)
        self.assertIn('design draft', spec['info']['title'])
        self.assertIn('not yet available', spec['info']['description'])
        self.assertIn('draft', spec['info']['version'])
        self.assertIn('Not live', spec['servers'][0]['description'])

    def test_header_and_footer_do_not_present_software_as_a_product(self):
        # The brand line and the footer notice are on every page. Until the
        # Challenge Management API exists (see the test above) they must not
        # call Sparked Live an AI or software platform.
        for name, source in self.pages.items():
            self.assertIn('<small>CREATOR NETWORK</small>', source, name)
            lowered = source.lower()
            for phrase in ('ai social', 'software platform', 'its software and challenge api'):
                self.assertNotIn(phrase, lowered, (name, phrase))
        # Pages that carry the general notice also state the API's status.
        # (The UK, Brazil and Mexico pages carry their own territory notice.)
        for slug in ('', 'creators', 'api', 'apply', 'managers', 'privacy', 'terms'):
            source = self.pages[(slug + '/' if slug else '') + 'index.html']
            footer = source[source.index('<footer'):]
            self.assertIn('Challenge Management API is in design and is not yet available', footer, slug)

    def test_localized_private_drafts_and_contact_destination(self):
        for slug, lang, country in [('uk', 'en', 'UK'), ('brazil', 'pt-BR', 'BR'), ('mexico', 'es-MX', 'MX')]:
            source = self.pages[slug + '/index.html']
            self.assertIn('<html lang="' + lang + '">', source)
            self.assertIn('value="' + country + '" selected', source)
            nodes = Document(source).nodes
            forms = [a for t, a in nodes if t == 'form']
            self.assertEqual(len(forms), 1)
            self.assertEqual(forms[0]['onsubmit'], 'return false')
            self.assertNotIn('action', forms[0])
            self.assertEqual(forms[0]['data-whatsapp'], '13053179940')
            self.assertFalse(any(a.get('type') == 'email' for t, a in nodes if t == 'input'))
            self.assertTrue(any('required' in a for t, a in nodes if a.get('id') == 'consent'))
            self.assertTrue(any('hidden' in a for t, a in nodes if 'data-review' in a))
            self.assertTrue(any('disabled' in a for t, a in nodes if 'data-prepare' in a))
            for tag, attrs in nodes:
                if tag == 'a' and attrs.get('href', '').startswith('https://wa.me/'):
                    self.assertEqual(urlparse(attrs['href']).path, '/13053179940')

    def test_internal_routes_anchors_and_unique_ids(self):
        for prefix in ['', '/sparked-live-site']:
            pages = self.pages if not prefix else build(pages_to_read=PAGES, BASE_PATH=prefix,
                    NETWORK_STATUS='live', BACKSTAGE_APPROVAL='test approval')[0]
            docs = {name: Document(source) for name, source in pages.items()}
            for name, doc in docs.items():
                ids = [a['id'] for _, a in doc.nodes if 'id' in a]
                self.assertEqual(len(ids), len(set(ids)), name)
                for tag, attrs in doc.nodes:
                    href = attrs.get('href', '')
                    if tag != 'a' or not href or urlparse(href).scheme:
                        continue
                    parsed = urlparse(href)
                    if parsed.path:
                        self.assertTrue(parsed.path.startswith(prefix + '/'), (name, href))
                        path = parsed.path[len(prefix):].lstrip('/')
                        target = path + 'index.html' if not path or path.endswith('/') else path
                    else:
                        target = name
                    if target.startswith('assets/'):
                        self.assertTrue((HERE / target).is_file(), (name, href))
                        continue
                    if target in STATIC_JSON:
                        continue
                    self.assertIn(target, docs, (name, href))
                    if parsed.fragment:
                        target_ids = [a.get('id') for _, a in docs[target].nodes]
                        self.assertIn(unquote(parsed.fragment), target_ids, (name, href))

    def test_operator_identity_and_no_stale_phone(self):
        for source in self.pages.values():
            self.assertIn('Derek Coleman &amp; Associates Inc., trading as Sparked Live Network', source)
            self.assertNotIn('856-448-4318', source)
            self.assertNotIn('267-343-9249', source)
            self.assertNotIn('Sparked Live Network Inc.', source)

    def test_openapi_spec_is_valid_json(self):
        built, _ = build(pages_to_read=STATIC_JSON)
        self.assertIn('api/openapi.json', built)
        spec = json.loads(built['api/openapi.json'])
        self.assertEqual(spec['openapi'], '3.1.0')
        self.assertIn('/challenges', spec['paths'])
        self.assertIn('/challenges/{challengeId}/leaderboard', spec['paths'])
        self.assertIn('/webhooks', spec['paths'])


if __name__ == '__main__':
    unittest.main()
