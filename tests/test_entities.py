"""Tests of chapter 10's entities and of the packs (chapters 10 and 11), each named with
the change it proves."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from checkli import core, records, yamlite  # noqa: E402
from checkli.cli import main  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_checkli import META, Fixture  # noqa: E402


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(['-C', root] + list(args))
    return code, out.getvalue()


class Project(unittest.TestCase):
    """a project started with `checkli init`, its model as entity files"""
    packs = ()

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='checkli-ent-')
        self.addCleanup(shutil.rmtree, self.dir)
        args = ['init']
        for pk in self.packs:
            args += ['--pack', pk]
        run(self.dir, *args)

    def write(self, rel, text):
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)

    def read(self, rel):
        with open(os.path.join(self.dir, rel), encoding='utf-8') as f:
            return f.read()

    def entity(self, folder, key, text):
        self.write(f'.checkli/model/{folder}/{key}.yaml', text)

    def check(self):
        p = core.Project(self.dir)
        return p, core.run_checks(p)[0]

    def codes(self):
        return sorted({x.code for x in self.check()[1]})

    def clean(self):
        p, stand = self.check()
        self.assertEqual([x.text() for x in stand], [])
        return p


class YamlSubset(unittest.TestCase):
    def test_10C2_reads_the_subset_as_text(self):
        doc = yamlite.load('a: NO\nb: 2.10\nc:\nl: [x, "y, z"]\nm: {k: v}\nt: |\n  one\n  two\nq: \'it\'\'s\'  # note\n')
        self.assertEqual(doc, {'a': 'NO', 'b': '2.10', 'c': None, 'l': ['x', 'y, z'], 'm': {'k': 'v'},
                               't': 'one\ntwo\n', 'q': "it's"})
        doc, pos = yamlite.load('---\nmetadata:\n  key: x\nspec:\n  items:\n  - a: 1\n    b: 2\n', positions=True)
        self.assertEqual(doc['spec']['items'], [{'a': '1', 'b': '2'}])
        self.assertEqual(pos[('spec', 'items', 0, 'b')], 7)

    def test_10C2_refuses_what_is_outside_it_with_the_line(self):
        for text, line in (('a: 1\nb: &x 2', 2), ('a: *x', 1), ('a: !!str 1', 1), ('a: 1\n---\nb: 2', 2),
                           ('a: 1\na: 2', 2), ('a: one\n  two', 2), ('a:\n\t- x', 2), ('a: b: c', 1)):
            with self.assertRaises(yamlite.YamlError) as e:
                yamlite.load(text)
            self.assertEqual(e.exception.line, line, text)

    def test_10C2_dump_quotes_what_other_readers_would_type(self):
        text = yamlite.dump({'a': 'yes', 'b': '2.10', 'c': '2026-12-08', 'd': 'plain words', 'e': 'x: y', 'f': ['1', 'two'],
                             'g': 'two\nlines\n', 'h': 3})
        self.assertIn('a: "yes"', text)
        self.assertIn('b: "2.10"', text)
        self.assertIn('d: plain words', text)
        self.assertIn('f: ["1", two]', text)
        self.assertIn('g: |\n  two\n  lines\n', text)
        self.assertIn('h: 3', text)
        self.assertEqual(yamlite.load(text)['g'], 'two\nlines\n')


    def test_10C2_what_dump_writes_every_reader_reads_the_same(self):
        cases = {'issue#4': 'x', 'k': ['b?', 'c:d', 'e#f'], 'nbsp': 'Note:\xa0x', 'f': '1.', 'g': '+0b11', 'h': '\n',
                 'i': 'a\n  \nb\n', 'j': '\x1b[0m\x7f\x85', 'l': '\xa0\n', 'm': 'say "hi" #now'}
        text = yamlite.dump(cases)
        self.assertEqual(yamlite.load(text), cases)
        self.assertIn('"issue#4": x', text)
        self.assertIn('f: "1."', text)
        self.assertIn('h: "\\n"', text)


class Entities(Project):
    def test_10C1_every_entity_has_the_envelope_and_its_kinds_schema(self):
        p = self.clean()
        self.assertEqual(p.model.get('Contract', 'spec-format').get('consumers'), ['ci'])
        code, out = run(self.dir, 'schema', 'Capability')
        s = json.loads(out)
        self.assertEqual(s['properties']['kind'], {'const': 'Capability'})
        self.assertEqual(s['properties']['spec']['properties']['goals']['items']['x-ref'], 'Goal')
        self.assertIn('owner', s['properties']['metadata']['required'])
        code, out = run(self.dir, 'kinds', '--json')
        self.assertIn('Capability', [k['kind'] for k in json.loads(out)['kinds']])

    def test_10C1_a_project_adds_a_kind_of_its_own(self):
        self.write('.checkli/kinds/Service.schema.json', json.dumps({
            'description': 'a service we run', 'x-checkli': {'layer': 'application', 'owner': 'required'},
            'properties': {'tier': {'type': 'integer', 'minimum': 1, 'maximum': 3}, 'runs': {'type': 'string', 'x-ref': 'Component'}},
            'required': ['tier']}))
        self.entity('services', 'search', 'apiVersion: checkli/v1\nkind: Service\nmetadata:\n  key: search\n  name: Search\n'
                                          '  owner: owner\nspec:\n  tier: 2\n  runs: ci\n')
        p = self.clean()
        self.assertEqual(p.model.get('Service', 'search').get('tier'), 2)
        self.entity('services', 'search', 'apiVersion: checkli/v1\nkind: Service\nmetadata:\n  key: search\n  name: Search\n'
                                          '  owner: owner\nspec:\n  tier: 7\n  runs: nothing\n  colour: red\n')
        self.assertEqual(self.codes(), ['CK-ENT-005', 'CK-ENT-006', 'CK-MOD-009'])

    def test_10C2_problems_carry_the_file_and_the_line(self):
        self.entity('goals', 'fast', 'apiVersion: checkli/v1\nkind: Goal\nmetadata:\n  key: fast\n  name: &a Fast\n  owner: owner\n')
        p, stand = self.check()
        self.assertEqual([(x.file, x.line, x.code) for x in stand], [('.checkli/model/goals/fast.yaml', 5, 'CK-ENT-001')])
        self.entity('goals', 'fast', 'apiVersion: checkli/v1\nkind: Goal\nmetadata:\n  key: quick\n  name: Fast\n  owner: owner\n'
                                     'spec:\n  parent: nowhere\n')
        p, stand = self.check()
        self.assertIn(('.checkli/model/goals/fast.yaml', 4, 'CK-ENT-004'), [(x.file, x.line, x.code) for x in stand])
        self.assertIn(('.checkli/model/goals/fast.yaml', 8, 'CK-MOD-009'), [(x.file, x.line, x.code) for x in stand])

    def test_10C2_the_wrong_folder_json_and_typing(self):
        self.write('.checkli/model/roles/fast.yaml', 'apiVersion: checkli/v1\nkind: Goal\nmetadata:\n  key: fast\n  name: F\n  owner: owner\n')
        self.assertIn('CK-ENT-004', self.codes())
        os.remove(os.path.join(self.dir, '.checkli/model/roles/fast.yaml'))
        self.write('.checkli/model/components/fast.json', json.dumps({'apiVersion': 'checkli/v1', 'kind': 'Component',
                                                                      'metadata': {'key': 'fast', 'name': 'NO', 'owner': 'owner'},
                                                                      'spec': {'status': 'active'}}))
        p = self.clean()
        self.assertEqual(p.model.get('Component', 'fast').name, 'NO')
        self.entity('processes', 'deliver', 'apiVersion: checkli/v1\nkind: Process\nmetadata:\n  key: deliver\n  name: D\n'
                                            '  owner: owner\nspec:\n  level: one\n  order: 1\n')
        self.assertIn('CK-ENT-005', self.codes())

    def test_10C3_the_records_log_shows_a_changed_or_removed_line(self):
        p = core.Project(self.dir)
        for status in ('approved', 'withdrawn'):
            core.record_row(p, '1.C1', status, 'owner', 'test', date='2026-12-08')
        core.record_row(p, '1.C1', 'reopened', 'owner', 'test', date='2026-12-08')
        p = core.Project(self.dir)
        self.assertEqual([r['status'] for r in p.records], ['approved', 'withdrawn', 'reopened'])
        log = self.read('.checkli/records.jsonl').split('\n')
        self.assertEqual(json.loads(log[1])['prev'], records.digest(log[0]))
        self.write('.checkli/records.jsonl', '\n'.join([log[0].replace('test', 'tested')] + log[1:]))
        p, stand = self.check()
        self.assertIn(('.checkli/records.jsonl', 2, 'CK-REC-012'), [(x.file, x.line, x.code) for x in stand])
        self.write('.checkli/records.jsonl', '\n'.join([log[0], log[2], '']))
        p, stand = self.check()
        self.assertIn(('.checkli/records.jsonl', 2, 'CK-REC-012'), [(x.file, x.line, x.code) for x in stand])

    def test_10C4_changes_as_entities_and_their_table_as_a_block(self):
        self.entity('changes', '2.C1', 'apiVersion: checkli/v1\nkind: Change\nmetadata:\n  key: 2.C1\n  name: Search\n'
                                       'spec:\n  where: Web\n  today: nothing\n  target: results while typing\n  status: proposed\n'
                                       '  home: .checkli/spec/two.md#21-search\n')
        self.write('.checkli/spec/two.md', '# 2 Two\n\n## 2.1 Search\n\n## 2.2 Changes\n\n<!-- generated: changes-2 -->\n<!-- end: changes-2 -->\n')
        cfg = self.read('.checkli/config.toml')
        self.write('.checkli/config.toml', cfg + '\n[[block]]\nfile = ".checkli/spec/two.md"\nname = "changes-2"\n'
                                                 'render = "changes-table"\nchapter = "2"\n')
        self.write('.checkli/packages.csv', self.read('.checkli/packages.csv') + 'two,Two,start,2.*,the second\n')
        run(self.dir, 'write')
        self.assertIn('| 2.C1 | Search | Web | nothing | results while typing | proposed |', self.read('.checkli/spec/two.md'))
        p = self.clean()
        c = p.changes['2.C1']
        self.assertEqual((c.heading, c.home, c.entity), ('2.1 Search', '.checkli/spec/two.md#21-search', True))

    def test_10C5_export_and_import_csv(self):
        code, out = run(self.dir, 'export', 'Capability')
        self.assertTrue(out.startswith('key,name,owner,lifecycle,description,parent,level'))
        self.assertIn('checks-in-ci,Check the specification on every push,owner,,,delivery,2', out)
        path = os.path.join(self.dir, 'caps.csv')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('key,name,owner,parent,level,goals,status,scope\n'
                    'fast-ci,Fast CI,owner,delivery,2,in-step,no,"{""answer"": ""later"", ""why"": ""2026-12-08""}"\n')
        run(self.dir, 'import', 'Capability', path)
        p = self.clean()
        self.assertEqual(p.model.get('Capability', 'fast-ci').get('scope'), {'answer': 'later', 'why': '2026-12-08'})


class Folder(Project):
    def test_10C7_sync_with_the_model_folder_written_another_way(self):
        self.write('.checkli/config.toml', self.read('.checkli/config.toml').replace('dir = ".checkli/model"', 'dir = "./.checkli/model/"'))
        run(self.dir, 'sync', '--to', 'sqlite:.checkli/c.db')
        code, out = run(self.dir, 'sync', '--from', 'sqlite:.checkli/c.db')
        self.assertNotIn('removed', out)
        self.assertEqual(len(core.Project(self.dir).model.all('Role')), 3)


class Decisions(Project):
    def test_10C10_a_decision_and_the_status_it_sets_are_kept_together(self):
        from checkli.store import Conflict, open_store
        self.entity('changes', '2.C1', 'apiVersion: checkli/v1\nkind: Change\nmetadata:\n  key: 2.C1\n  name: Two\n'
                                       'spec:\n  target: something\n  status: proposed\n')
        self.write('.checkli/packages.csv', self.read('.checkli/packages.csv') + 'two,Two,start,2.*,the second\n')
        db = open_store('sqlite:' + os.path.join(self.dir, 'c.db'))
        self.addCleanup(db.close)
        from checkli.store import sync_to
        sync_to(core.Project(self.dir), db)
        doc = db.get('Change', '2.C1')
        doc['spec']['status'] = 'approved'
        row = {'change': '2.C1', 'status': 'approved', 'date': '2026-12-08', 'by': 'owner', 'ref': 'r', 'target': 'x'}
        with self.assertRaises(Conflict):
            db.decide(row, doc, if_match='0' * 16, actor='ann')
        self.assertEqual(db.record_lines(), [], 'the record went with the status that failed')
        db.decide(row, doc, if_match=db.etag_of('Change', '2.C1'), actor='ann')
        self.assertEqual(len(db.record_lines()), 1)
        self.assertEqual(db.get('Change', '2.C1')['spec']['status'], 'approved')


class Migrate(unittest.TestCase):
    def test_10C5_migrate_moves_the_tables_and_the_records(self):
        f = Fixture()
        self.addCleanup(shutil.rmtree, f.dir)
        for name, text in META.items():
            f.write(f'model/{name}', text)
        f.write('checkli.toml', f.read('checkli.toml') + '\n[model]\ndir = "model"\n')
        before = core.Project(f.dir)
        self.assertEqual([x.text() for x in core.run_checks(before)[0]], [])
        code, out = f.run('migrate')
        self.assertIn('removed model/areas.csv', out)
        self.assertFalse(os.path.exists(os.path.join(f.dir, 'spec/records.csv')))
        self.assertIn('records = "spec/records.jsonl"', f.read('checkli.toml'))
        p = core.Project(f.dir)
        self.assertEqual([x.text() for x in core.run_checks(p)[0]], [])
        self.assertEqual(p.model.count(), before.model.count())
        self.assertEqual(len(p.records), len(before.records))
        self.assertIn('consulted: [reviewer]', f.read('model/processes/type.yaml'))
        self.assertIn('  parent: search\n  level: 2\n', f.read('model/capabilities/type-ahead.yaml'))


class Stores(Project):
    """the same entities in files, SQLite and, when CHECKLI_TEST_POSTGRES names one, Postgres"""

    def stores(self):
        from checkli.store import open_store
        out = [open_store('sqlite:' + os.path.join(self.dir, 'test.db'))]
        url = os.environ.get('CHECKLI_TEST_POSTGRES')
        if url:
            out.append(open_store(url))
        for db in out:
            self.addCleanup(db.close)
        return out

    def test_10C6_one_interface_the_same_etag_and_conflicts(self):
        from checkli import store
        files = core.Project(self.dir)
        for db in self.stores():
            store.sync_to(files, db)
            p = core.Project(self.dir, store=db)
            self.assertEqual([x.text() for x in core.run_checks(p)[0]], [], db.name)
            for e in files.model.entities():
                self.assertEqual(db.etag_of(e.kind, e.key), store.etag(store.canonical(e.doc, files.model.registry)), db.name)
            doc, tag = db.get('Goal', 'in-step'), db.etag_of('Goal', 'in-step')
            doc['metadata']['name'] = 'In step'
            with self.assertRaises(store.Conflict):
                db.put(doc, if_match='0' * 16, actor='someone')
            with self.assertRaises(store.Conflict):
                db.put(doc, create=True, actor='someone')
            new = db.put(doc, if_match=tag, actor='someone', relations=[('parent', 'Goal', 'x')])
            self.assertNotEqual(new, tag)
            self.assertEqual(db.related('Goal', 'in-step')[0], [('parent', 'Goal', 'x')])
            self.assertEqual(db.audit_log(1)[0]['action'], 'update')
            self.assertEqual([r['key'] for r in db.search('IN STEP')], ['in-step'])
            db.delete('Goal', 'in-step', if_match=new, actor='someone')
            self.assertIsNone(db.get('Goal', 'in-step'))
            with self.assertRaises(store.NotFound):
                db.delete('Goal', 'in-step')

    def test_10C7_sync_both_ways_and_the_database_as_the_truth(self):
        p = core.Project(self.dir)
        core.record_row(p, '1.C1', 'approved', 'owner', 'test', date='2026-12-08')
        db_path = os.path.join(self.dir, '.checkli', 'checkli.db')
        code, out = run(self.dir, 'sync', '--to', 'sqlite:.checkli/checkli.db')
        self.assertIn('holds 11 entities and 1 records', out)
        self.write('.checkli/config.toml', self.read('.checkli/config.toml')
                   + '\n[workspace]\ntruth = "database"\nstore = "sqlite:.checkli/checkli.db"\n')
        from checkli.store import open_store
        db = open_store('sqlite:' + db_path)
        doc = db.get('Component', 'ci')
        doc['metadata']['name'] = 'Continuous integration'
        db.put(doc, if_match=db.etag_of('Component', 'ci'), actor='someone')
        q = core.Project(self.dir)
        core.record_row(q, '1.C1', 'reopened', 'owner', 'test', date='2026-12-08', actor='someone')
        q.close()
        db.close()
        p = core.Project(self.dir)          # the truth is the database
        self.addCleanup(p.close)
        self.assertEqual(p.model.get('Component', 'ci').name, 'Continuous integration')
        self.assertEqual([r['status'] for r in p.records], ['approved', 'reopened'])
        self.assertEqual([x.text() for x in core.run_checks(p)[0]], [])
        code, out = run(self.dir, 'sync')       # from the database, the files are the export
        self.assertIn('wrote 11 entity files and 2 records', out)
        self.assertIn('name: Continuous integration', self.read('.checkli/model/components/ci.yaml'))
        log = self.read('.checkli/records.jsonl').split('\n')
        self.assertEqual(json.loads(log[1])['prev'], records.digest(log[0]))
        code, out = run(self.dir, 'sync', '--to', 'sqlite:.checkli/other.db')
        self.assertEqual(code, 0)


class Company(Project):
    packs = ('enterprise',)

    def test_10C13_the_kinds_of_a_whole_company_by_layer(self):
        p = self.clean()
        layers = {k.layer for k in p.model.registry.kinds.values()}
        self.assertEqual(layers, {'strategy', 'business', 'application', 'technology', 'governance'})
        for k in ('ValueStream', 'KPI', 'OrganisationUnit', 'BusinessObject', 'Technology', 'Location', 'Requirement',
                  'Risk', 'Control', 'Decision', 'Initiative', 'Team'):
            self.assertIn(k, p.model.registry.kinds)
        self.entity('risks', 'outage', 'apiVersion: checkli/v1\nkind: Risk\nmetadata:\n  key: outage\n  name: CI is down\n'
                                       '  owner: owner\nspec:\n  likelihood: 4\n  impact: 4\n  affects: [Component/ci]\n')
        self.assertEqual(self.codes(), ['CK-EA-001'])
        self.entity('requirements', 'fast', 'apiVersion: checkli/v1\nkind: Requirement\nmetadata:\n  key: fast\n  name: Fast\n'
                                            '  owner: owner\nspec:\n  type: quality\n')
        self.assertEqual(self.codes(), ['CK-EA-001', 'CK-EA-002'])

    def test_10C13_an_unknown_pack_and_a_kind_of_a_pack_not_named(self):
        self.entity('domains', 'x', 'apiVersion: checkli/v1\nkind: Domain\nmetadata:\n  key: x\n  name: X\n  owner: owner\n')
        self.assertEqual(self.codes(), ['CK-ENT-003'])


if __name__ == '__main__':
    unittest.main()
