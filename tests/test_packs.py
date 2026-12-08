"""Tests of the packs and the exchange formats (chapters 10 and 11), each named with the
change it proves."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from checkli import core, exchange  # noqa: E402
from checkli.api import API  # noqa: E402
from test_entities import Project, run  # noqa: E402

DDD = {
    'teams/search-team.yaml': 'apiVersion: checkli/v1\nkind: Team\nmetadata:\n  key: search-team\n  name: Search\nspec:\n  group: team-search\n',
    'teams/shop-team.yaml': 'apiVersion: checkli/v1\nkind: Team\nmetadata:\n  key: shop-team\n  name: Shop\n',
    'subdomains/catalogue.yaml': 'apiVersion: checkli/v1\nkind: Subdomain\nmetadata:\n  key: catalogue\n  name: Catalogue\n  owner: owner\n'
                                 'spec:\n  domain: delivery-domain\n  type: supporting\n  complexity: 2\n  differentiation: 2\n',
    'bounded-contexts/search.yaml': 'apiVersion: checkli/v1\nkind: BoundedContext\nmetadata:\n  key: search\n  name: Search\n  owner: search-team\n'
                                    'spec:\n  subdomain: change-control\n  components: [search-service]\n',
    'bounded-contexts/shop.yaml': 'apiVersion: checkli/v1\nkind: BoundedContext\nmetadata:\n  key: shop\n  name: Shop\n  owner: shop-team\n'
                                  'spec:\n  subdomain: catalogue\n  components: [web]\n',
    'components/search-service.yaml': 'apiVersion: checkli/v1\nkind: Component\nmetadata:\n  key: search-service\n  name: Search service\n'
                                      '  owner: search-team\nspec:\n  status: active\n  sourcing: build\n  code: src/search\n',
    'components/web.yaml': 'apiVersion: checkli/v1\nkind: Component\nmetadata:\n  key: web\n  name: Web\n  owner: shop-team\nspec:\n  status: active\n',
    'contracts/search-api.yaml': 'apiVersion: checkli/v1\nkind: Contract\nmetadata:\n  key: search-api\n  name: The search API\n  owner: search-team\n'
                                 'spec:\n  type: api\n  provider: search-service\n  consumers: [web]\n  version: "2"\n'
                                 '  pattern: [customer-supplier, open-host-service, anticorruption-layer]\n',
    'terms/listing.yaml': 'apiVersion: checkli/v1\nkind: Term\nmetadata:\n  key: listing\n  name: Listing\nspec:\n  context: search\n'
                          '  definition: what a search shows for one product\n  avoid: [hit]\n',
}


class DomainDrivenDesign(Project):
    packs = ('ddd',)

    def setUp(self):
        super().setUp()
        for rel, text in DDD.items():
            self.entity(*rel[:-5].split('/'), text)
        self.write('src/search/rank.py', 'def rank(listings):\n    return sorted(listings)\n')

    def test_11C1_packs_bring_their_kinds_and_the_packs_they_need(self):
        p = self.clean()
        self.assertEqual(p.model.pack_names, ['core', 'enterprise', 'ddd'])
        self.assertIn('BusinessObject', p.model.registry.kinds)
        self.assertIn('pattern', p.model.registry.get('Contract').spec)
        api = API(p)
        index = api.index()
        self.assertEqual([v['view'] for v in index['views'] if v['pack'] == 'ddd'], ['context-map', 'core-domain-chart', 'glossary'])
        self.assertIn('core subdomain', index['words'])
        self.write('.checkli/config.toml', self.read('.checkli/config.toml').replace('packs = ["enterprise", "ddd"]', 'packs = ["ddd", "bpm"]'))
        self.assertIn('CK-ENT-008', self.codes())

    def test_11C2_11C3_11C6_subdomains_contexts_aggregates_and_events(self):
        self.entity('aggregates', 'listing-set', 'apiVersion: checkli/v1\nkind: Aggregate\nmetadata:\n  key: listing-set\n  name: Listings\n'
                                                 'spec:\n  context: search\n  models: order\n  invariants: [one listing a product]\n'
                                                 '  events: [indexed]\n')
        self.entity('domain-events', 'indexed', 'apiVersion: checkli/v1\nkind: DomainEvent\nmetadata:\n  key: indexed\n  name: Indexed\n'
                                                'spec:\n  publisher: search\n  consumers: [shop]\n')
        p = self.clean()
        self.assertEqual(p.model.get('Subdomain', 'catalogue').get('complexity'), 2)
        self.entity('domain-events', 'indexed', 'apiVersion: checkli/v1\nkind: DomainEvent\nmetadata:\n  key: indexed\n  name: Indexed\n'
                                                'spec:\n  consumers: [shop]\n')
        self.assertEqual(self.codes(), ['CK-MOD-013'])     # one publisher, always

    def test_11C4_a_word_to_avoid_in_the_code_of_a_context(self):
        self.write('src/search/rank.py', 'def rank(listings):\n    # each hit is a listing\n    return sorted(listings)\n')
        p, stand = self.check()
        self.assertEqual([(x.file, x.line, x.code) for x in stand], [('src/search/rank.py', 2, 'CK-DDD-006')])
        self.assertIn('"Listing"', stand[0].message)

    def test_11C5_the_context_map_from_the_contracts(self):
        out = os.path.join(self.dir, 'dist')
        run(self.dir, 'build', '--out', out)
        with open(os.path.join(out, 'api/v1/contracts/search-api.json'), encoding='utf-8') as f:
            c = json.load(f)
        self.assertEqual(c['spec']['pattern'], ['customer-supplier', 'open-host-service', 'anticorruption-layer'])
        self.entity('contracts', 'search-api', DDD['contracts/search-api.yaml'].replace(
            '  pattern: [customer-supplier, open-host-service, anticorruption-layer]\n', ''))
        self.assertEqual(self.codes(), ['CK-DDD-002'])

    def test_11C7_the_rules_of_domain_driven_design(self):
        self.entity('contracts', 'search-api', DDD['contracts/search-api.yaml'].replace(
            '[customer-supplier, open-host-service, anticorruption-layer]', '[partnership, conformist, anticorruption-layer]'))
        self.entity('bounded-contexts', 'shop', DDD['bounded-contexts/shop.yaml'].replace('owner: shop-team', 'owner: owner')
                    .replace('[web]', '[web, search-service]'))
        self.entity('terms', 'listing-2', DDD['terms/listing.yaml'].replace('key: listing', 'key: listing-2'))
        self.entity('subdomains', 'change-control', 'apiVersion: checkli/v1\nkind: Subdomain\nmetadata:\n  key: change-control\n'
                                                    '  name: Change control\n  owner: owner\nspec:\n  domain: delivery-domain\n  type: core\n')
        self.entity('components', 'search-service', DDD['components/search-service.yaml'].replace('sourcing: build', 'sourcing: saas'))
        self.assertEqual(self.codes(), ['CK-DDD-001', 'CK-DDD-004', 'CK-DDD-005', 'CK-DDD-007', 'CK-DDD-008', 'CK-DDD-009'])
        self.entity('contracts', 'search-api', DDD['contracts/search-api.yaml'].replace(
            '[customer-supplier, open-host-service, anticorruption-layer]', '[shared-kernel]'))
        self.assertIn('CK-DDD-003', self.codes())

    def test_11C14_context_maps_out_and_in_as_cml(self):
        code, cml = run(self.dir, 'export', '--format', 'cml')
        self.assertIn('search [U,S,OHS]->[D,C,ACL] shop : search_api', cml)
        self.assertIn('type = CORE_DOMAIN', cml)
        self.assertIn('BoundedContext search implements change_control', cml)
        other = tempfile.mkdtemp(prefix='checkli-cml-')
        self.addCleanup(shutil.rmtree, other)
        run(other, 'init', '--pack', 'ddd')
        path = os.path.join(other, 'map.cml')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(cml)
        run(other, 'import', path, '--format', 'cml', '--owner', 'core-team')
        p = core.Project(other)
        self.assertEqual(p.model.get('Contract', 'search-api').get('pattern'),
                         ['customer-supplier', 'open-host-service', 'anticorruption-layer'])
        self.assertEqual(p.model.get('BoundedContext', 'search').get('subdomain'), 'change-control')
        self.assertEqual(p.model.get('Subdomain', 'catalogue').get('type'), 'supporting')


class Togaf(Project):
    packs = ('togaf',)

    def test_11C13_the_adm_template_and_a_clean_start(self):
        p = self.clean()
        adm = [e for e in p.model.all('Process') if e.get('parent') == 'adm']
        self.assertEqual(len(adm), 10)
        self.assertIn('In Checkli: checkli check in CI', p.model.get('Process', 'adm-g-governance').meta['description'])

    def test_11C8_lifecycle_landscapes_and_retired_references(self):
        self.entity('components', 'old-ci', 'apiVersion: checkli/v1\nkind: Component\nmetadata:\n  key: old-ci\n  name: Old CI\n'
                                            '  owner: owner\n  lifecycle: retired\n')
        self.entity('contracts', 'spec-format', self.read('.checkli/model/contracts/spec-format.yaml').replace('consumers: [ci]', 'consumers: [ci, old-ci]'))
        self.assertEqual(self.codes(), ['CK-TOGAF-007'])
        self.entity('components', 'new-ci', 'apiVersion: checkli/v1\nkind: Component\nmetadata:\n  key: new-ci\n  name: New CI\n'
                                            '  owner: owner\n  lifecycle: target\n')
        self.assertEqual(self.codes(), ['CK-TOGAF-001', 'CK-TOGAF-007'])

    def test_11C9_11C10_principles_and_standards(self):
        self.entity('decisions', 'yaml', 'apiVersion: checkli/v1\nkind: Decision\nmetadata:\n  key: yaml\n  name: YAML\n  owner: owner\n'
                                         'spec:\n  status: accepted\n')
        self.entity('standards', 'jenkins', 'apiVersion: checkli/v1\nkind: Standard\nmetadata:\n  key: jenkins\n  name: Jenkins\n'
                                            '  owner: owner\nspec:\n  ring: hold\n  category: ci\n')
        self.entity('components', 'ci', self.read('.checkli/model/components/ci.yaml') + '  standards: [jenkins]\n')
        self.assertEqual(self.codes(), ['CK-TOGAF-002', 'CK-TOGAF-004'])
        p = core.Project(self.dir)
        core.record_row(p, 'ci', 'waived', 'owner', 'a dispensation', code='CK-TOGAF-004', until='2099-01-01')
        self.assertEqual(self.codes(), ['CK-TOGAF-002'])

    def test_11C11_transitions_follow_the_order_of_the_work(self):
        self.write('.checkli/packages.csv', self.read('.checkli/packages.csv') + 'later,Later,start,,the later work\n')
        t = 'apiVersion: checkli/v1\nkind: Transition\nmetadata:\n  key: {k}\n  name: {k}\n  owner: owner\nspec:\n  date: "{d}"\n  packages: [{p}]\n'
        self.entity('transitions', 'one', t.format(k='one', d='2099-01-01', p='later'))
        self.entity('transitions', 'two', t.format(k='two', d='2099-06-01', p='start'))
        self.assertIn('CK-TOGAF-003', self.codes())
        self.entity('transitions', 'one', t.format(k='one', d='2020-01-01', p='start'))
        self.entity('transitions', 'two', t.format(k='two', d='2099-06-01', p='later'))
        self.assertEqual(self.codes(), ['CK-TOGAF-006'])   # 'one' was to be reached in 2020 and is not

    def test_11C12_every_concern_is_answered(self):
        self.entity('stakeholders', 'auditors', 'apiVersion: checkli/v1\nkind: Stakeholder\nmetadata:\n  key: auditors\n'
                                                '  name: Auditors\n  owner: owner\nspec:\n  concerns: [who decided what]\n')
        self.assertEqual(self.codes(), ['CK-TOGAF-005'])
        self.entity('viewpoints', 'audit', 'apiVersion: checkli/v1\nkind: Viewpoint\nmetadata:\n  key: audit\n  name: Audit\n'
                                           '  owner: owner\nspec:\n  stakeholders: [auditors]\n  concerns: [who decided what]\n'
                                           '  kinds: [Change, Ledger]\n  views: [records, ledger]\n')
        self.assertEqual(self.codes(), ['CK-TOGAF-008'])


class Interchange(Project):
    packs = ('enterprise',)

    def test_10C14_archimate_out_and_back_in(self):
        code, xml = run(self.dir, 'export', '--format', 'archimate')
        self.assertIn('xsi:type="Capability"', xml)
        self.assertIn('xsi:type="Gap"', xml)
        self.assertIn('xsi:type="Realization"', xml)
        before = core.Project(self.dir)
        other = tempfile.mkdtemp(prefix='checkli-am-')
        self.addCleanup(shutil.rmtree, other)
        run(other, 'init', '--pack', 'enterprise')
        for d in os.listdir(os.path.join(other, '.checkli/model')):
            shutil.rmtree(os.path.join(other, '.checkli/model', d))
        path = os.path.join(other, 'model.xml')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(xml)
        run(other, 'import', path, '--format', 'archimate')
        after = core.Project(other)
        self.assertEqual(sorted(e.id for e in after.model.entities()), sorted(e.id for e in before.model.entities()))
        for e in before.model.entities():
            self.assertEqual(after.model.get(e.kind, e.key).doc, e.doc, e.id)

    def test_10C14_bpmn_out_and_back_in(self):
        code, xml = run(self.dir, 'export', '--format', 'bpmn')
        self.assertIn('<bpmn:task id="Activity_build_change" name="Build an approved change"', xml)
        self.assertIn('<bpmn:lane id="Lane_Process_deliver_builder" name="builder">', xml)
        self.assertIn('<bpmndi:BPMNShape', xml)
        docs = exchange.bpmn_in(core.Project(self.dir), xml)
        self.assertEqual([(d['metadata']['key'], d['spec'].get('parent'), d['metadata'].get('owner')) for d in docs],
                         [('deliver-a-change', None, None), ('build-an-approved-change', 'deliver-a-change', 'builder')])

    def test_10C14_a_contract_from_its_openapi_definition(self):
        self.write('apis/search.json', json.dumps({'openapi': '3.1.0', 'info': {'title': 'Search API', 'version': '2.1.0'}}))
        run(self.dir, 'import', os.path.join(self.dir, 'apis/search.json'), '--format', 'openapi', '--owner', 'owner',
            '--provider', 'repository', '--consumers', 'ci')
        p = self.clean()
        c = p.model.get('Contract', 'search-api')
        self.assertEqual((c.get('type'), c.get('version'), c.get('definition')), ('api', '2.1.0', 'apis/search.json'))
        self.write('apis/search.json', json.dumps({'openapi': '3.1.0', 'info': {'title': 'Search API', 'version': '3.0.0'}}))
        self.assertEqual(self.codes(), ['CK-META-010'])


if __name__ == '__main__':
    unittest.main()
