"""Checkli's tests. Each test is named with the change it proves (1C1 = 1.C1); the
fixtures are small projects written into a temporary folder."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from checkli import core  # noqa: E402
from checkli.cli import main  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def slurp(path):
    with open(path, encoding='utf-8') as f:
        return f.read()

CONFIG = """
[project]
name = "demo"
docs = ["*.md", "spec/*.md"]

[changes]
files = ["spec/*.md"]
id = '\\d+\\.C\\d+'
records = "spec/records.csv"
roles = ["owner"]
packages = "spec/packages.csv"

[[table]]
name = "caps"
path = "spec/caps.csv"
key = "key"
answer = { status = "status", built = ["built"], changes = "changes", scope = "scope" }
[table.columns]
status = { values = ["built", "no"] }
changes = { refs = "change", many = ";", pattern = '\\d+\\.C\\d+', what = "a change's number" }
spec = { refs = "heading" }

[[table]]
name = "scope"
path = "spec/scope.csv"
key = "key"
[table.columns]
scope = { values = ["later"] }

[[block]]
file = "README.md"
name = "status"
"""

CHAPTER = """# 1 Demo

## 1.1 Something

## 1.2 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 1.C1 | First | CLI | nothing | the first thing | built |
| 1.C2 | Second | CLI | nothing | the second thing | approved |
| 1.C3 | Third | CLI | nothing | the third thing | approved |
"""


class Fixture:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix='checkli-test-')
        self.write('checkli.toml', CONFIG)
        self.write('spec/one.md', CHAPTER)
        self.write('spec/packages.csv', 'key,package,needs,changes,note\nfirst,First,,1.C1 ; 1.C2,the first\n'
                                        'second,Second,first,1.C3,the second\n')
        self.write('spec/caps.csv', 'key,status,changes,spec\nthing,built,1.C1,spec/one.md#11-something\n'
                                    'other,no,1.C2,spec/one.md\n')
        self.write('spec/scope.csv', 'key,scope,why\n')
        self.write('README.md', '# demo\n\n<!-- generated: status -->\n<!-- end: status -->\n')
        self.write('spec/records.csv', 'change,status,date,by,ref,target,code,until,note\n')
        p = core.Project(self.dir)
        for cid in ('1.C1', '1.C2', '1.C3'):
            core.record_row(p, cid, 'approved', 'owner', 'test', date='2026-12-07')
        core.blocks(core.Project(self.dir), write=True)

    def write(self, rel, text):
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(textwrap.dedent(text) if not text.startswith('\n') else text)

    def read(self, rel):
        with open(os.path.join(self.dir, rel), encoding='utf-8') as f:
            return f.read()

    def replace(self, rel, old, new):
        text = self.read(rel)
        assert old in text, old
        self.write(rel, text.replace(old, new))

    def check(self):
        p = core.Project(self.dir)
        stand, held = core.run_checks(p)
        return p, stand, held

    def codes(self):
        return sorted({x.code for x in self.check()[1]})

    def run(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(['-C', self.dir] + list(args))
        return code, out.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(shutil.rmtree, self.f.dir)


class Register(Base):
    def test_1C1_reads_the_changes_from_a_table(self):
        p, stand, _ = self.f.check()
        self.assertEqual(list(p.changes), ['1.C1', '1.C2', '1.C3'])
        c = p.changes['1.C2']
        self.assertEqual((c.title, c.where, c.target, c.status), ('Second', 'CLI', 'the second thing', 'approved'))
        self.assertEqual((c.file, c.heading, c.anchor), ('spec/one.md', '1.2 Changes', '12-changes'))
        self.assertEqual(stand, [])

    def test_1C2_a_malformed_or_repeated_number_and_an_unknown_status(self):
        self.f.replace('spec/one.md', '| 1.C3 | Third', '| 1.X3 | Third')
        self.f.replace('spec/one.md', '| 1.C2 | Second | CLI | nothing | the second thing | approved |',
                       '| 1.C1 | Second | CLI | nothing | the second thing | maybe |')
        codes = self.f.codes()
        self.assertIn('CK-REG-001', codes)
        self.assertIn('CK-REG-002', codes)

    def test_1C2_an_unknown_status(self):
        self.f.replace('spec/one.md', 'the third thing | approved', 'the third thing | maybe')
        self.assertIn('CK-REG-003', self.f.codes())

    def test_1C3_every_live_change_in_exactly_one_package_and_no_cycle(self):
        self.f.write('spec/packages.csv', 'key,package,needs,changes,note\nfirst,First,second,1.C1 ; 1.C2,a\n'
                                          'second,Second,first,1.C2,b\n')
        codes = self.f.codes()
        self.assertIn('CK-PKG-006', codes)   # 1.C2 in two packages
        self.assertIn('CK-PKG-008', codes)   # each waits for the other
        self.assertIn('CK-PKG-009', codes)   # 1.C3 in none

    def test_1C3_runs_and_chapters(self):
        self.f.write('spec/packages.csv', 'key,package,needs,changes,note\nall,All,,1.*,a\n')
        self.assertEqual(self.f.codes(), [])
        self.f.write('spec/packages.csv', 'key,package,needs,changes,note\nall,All,,1.C1-1.C3,a\n')
        self.assertEqual(self.f.codes(), [])

    def test_1C4_a_reference_to_an_unknown_change(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,1.C9')
        self.assertIn('CK-MOD-006', self.f.codes())


class Records(Base):
    def test_2C1_an_approved_change_needs_a_record_by_a_role(self):
        self.f.write('spec/records.csv', 'change,status,date,by,ref,target,code,until,note\n'
                                         '1.C1,approved,2026-12-07,someone,x,abc,,,\n')
        codes = self.f.codes()
        self.assertIn('CK-REC-001', codes)   # 1.C2 and 1.C3 have none
        self.assertIn('CK-REC-006', codes)   # someone is no role

    def test_2C2_an_edited_target_makes_the_approval_stale(self):
        self.f.replace('spec/one.md', 'the second thing', 'the second thing, and more')
        p, stand, _ = self.f.check()
        self.assertEqual([(x.code, x.subject) for x in stand], [('CK-REC-002', '1.C2')])
        self.f.replace('spec/one.md', 'the second thing, and more', 'the  second   thing')
        self.assertEqual(self.f.codes(), [], 'whitespace does not count')

    def test_2C3_record_writes_the_fingerprint_of_the_target(self):
        self.f.replace('spec/one.md', 'the third thing', 'the third thing, rewritten')
        self.assertIn('CK-REC-002', self.f.codes())
        code, out = self.f.run('record', '1.C3', 'approved', '--by', 'owner', '--ref', '#2')
        self.assertEqual(code, 0)
        self.assertIn(core.fingerprint('the third thing, rewritten'), self.f.read('spec/records.csv'))
        self.assertEqual(self.f.codes(), [])

    def test_2C4_a_waiver_holds_a_problem_until_its_date(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,')
        self.assertEqual(self.f.codes(), ['CK-MOD-011'])
        self.f.run('record', 'other', 'waived', '--by', 'owner', '--ref', '#3', '--code', 'CK-MOD-011',
                   '--until', '2999-01-01')
        p, stand, held = self.f.check()
        self.assertEqual((stand, [x.code for x in held]), ([], ['CK-MOD-011']))
        self.f.replace('spec/records.csv', '2999-01-01', '2000-01-01')
        self.assertEqual(self.f.codes(), ['CK-MOD-011', 'CK-REC-011'])


class Model(Base):
    def test_4C1_values_and_references_are_checked(self):
        self.f.write('spec/caps.csv', 'key,status,changes,spec\nthing,built,1.C1,spec/one.md#nowhere\n'
                                      'thing,maybe,1.C2,spec/none.md\nBad_Key,no,1.C3,spec/one.md\n')
        codes = self.f.codes()
        for c in ('CK-MOD-002', 'CK-MOD-003', 'CK-MOD-004', 'CK-MOD-008'):
            self.assertIn(c, codes)

    def test_4C2_a_row_not_built_needs_a_change_or_a_scope_row(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,')
        self.assertEqual(self.f.codes(), ['CK-MOD-011'])
        self.f.write('spec/scope.csv', 'key,scope,why\nother,later,not now\n')
        self.assertEqual(self.f.codes(), [])
        self.f.replace('spec/caps.csv', 'thing,built,1.C1', 'thing,built,1.C2')
        self.assertIn('CK-MOD-010', self.f.codes())

    def test_4C3_a_reference_of_the_wrong_form(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,1.C2 ; chapter-1')
        p, stand, _ = self.f.check()
        msgs = [x.message for x in stand if x.code == 'CK-MOD-005']
        self.assertEqual(len(msgs), 1)
        self.assertIn("a change's number", msgs[0])


class Pages(Base):
    def test_5C1_links_and_anchors_resolve(self):
        self.f.write('spec/two.md', '# 2 Two\n\n## 2.1 Here {#here}\n\n[ok](./one.md#11-something) '
                                    '[gone](./none.md) [bad](./one.md#nowhere) [web](https://example.com/x)\n')
        p, stand, _ = self.f.check()
        self.assertEqual(sorted(x.code for x in stand), ['CK-LNK-001', 'CK-LNK-002', 'CK-LNK-003'])

    def test_5C2_generated_blocks_are_written_and_checked(self):
        self.assertIn('| approved | 2 |', self.f.read('README.md'))
        self.f.replace('spec/one.md', 'the third thing | approved', 'the third thing | built')
        self.assertEqual(self.f.codes(), ['CK-BLK-002'])
        code, out = self.f.run('write')
        self.assertIn('wrote README.md', out)
        self.assertIn('| built | 2 |', self.f.read('README.md'))
        self.assertEqual(self.f.codes(), [])


class Outputs(Base):
    def test_6C1_status_counts_and_lists(self):
        code, out = self.f.run('status')
        self.assertIn('approved 2', out)
        self.assertIn('approved, not built: 2', out)
        code, out = self.f.run('status', '--csv')
        self.assertTrue(out.startswith('change,title,status,package,approved,by,approval,file,line,ran'))
        self.assertIn('1.C2,Second,approved,first,2026-12-07,owner,current', out)

    def test_6C2_site_writes_an_escaped_page(self):
        self.f.replace('spec/one.md', '| Second |', '| Second <script>x</script> |')
        out = os.path.join(self.f.dir, '_site')
        code, _ = self.f.run('site', out, '--json')
        page = json.loads(self.f.read('_site/api/v1/pages/spec/one.json'))['html']
        self.assertIn('Second &lt;script&gt;x&lt;/script&gt;', page)
        self.assertNotIn('<script>x', page)
        self.assertEqual(json.loads(self.f.read('_site/api/v1/changes/1.C2.json'))['title'], 'Second <script>x</script>')
        data = json.loads(self.f.read('_site/checkli.json'))
        self.assertEqual(len(data['changes']), 3)

    def test_6C5_problems_as_text_github_and_json(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,1.C9')
        code, out = self.f.run('check')
        self.assertEqual(code, 1)
        self.assertRegex(out, r'spec/caps\.csv:3: CK-MOD-006: ')
        code, out = self.f.run('check', '--format', 'github')
        self.assertIn('::error file=spec/caps.csv,line=3,title=CK-MOD-006::', out)
        code, out = self.f.run('check', '--format', 'json')
        self.assertEqual(json.loads(out)['problems'][0]['code'], 'CK-MOD-006')


class Agents(Base):
    def test_7C1_show_prints_the_row_its_package_and_its_records(self):
        code, out = self.f.run('show', '1.C2')
        self.assertIn('1.C2  Second', out)
        self.assertIn('package  first', out)
        self.assertIn('record   2026-12-07 approved by owner, test', out)
        self.assertIn('named by caps: other', out)
        code, out = self.f.run('show', '1.C2', '--json')
        self.assertEqual(json.loads(out)['approval'], 'current')

    def test_7C3_next_takes_the_first_package_whose_needs_are_built(self):
        code, out = self.f.run('next')
        self.assertIn('1.C2', out)
        self.assertNotIn('1.C3', out)   # its package waits for the first
        self.f.replace('spec/one.md', 'the second thing | approved', 'the second thing | built')
        code, out = self.f.run('next')
        self.assertIn('1.C3', out)

    def test_7C4_the_rules_block_carries_the_rules(self):
        self.f.write('AGENTS.md', '# rules\n\n<!-- generated: rules -->\n<!-- end: rules -->\n')
        self.f.write('checkli.toml', self.f.read('checkli.toml') + '\n[[block]]\nfile = "AGENTS.md"\nname = "rules"\n'
                                                                     'render = "agents"\n')
        self.f.run('write')
        text = self.f.read('AGENTS.md')
        self.assertIn('Build only a change whose status is `approved`', text)
        self.assertIn('(`1.C1`, `1.C2`)', text)
        self.assertIn('by role (`owner`)', text)


class Hygiene(Base):
    def test_8C1_finds_mail_addresses_keys_and_private_names_and_never_prints_them(self):
        mail = 'someone' + '@' + 'mail.invalid-host.ch'
        key = '-----BEGIN ' + 'RSA PRIVATE KEY-----'
        self.f.write('notes.txt', f'write to {mail}\n{key}\nok: {"x" + "@" + "users.noreply.github.com"}\nthe host zeta-7\n')
        names = os.path.join(self.f.dir, '..', os.path.basename(self.f.dir) + '-names.txt')
        with open(names, 'w') as fh:
            fh.write('machine\tzeta-\\d\n')
        self.addCleanup(os.remove, names)
        os.environ['CHECKLI_NAMES_FILE'] = names
        self.addCleanup(os.environ.pop, 'CHECKLI_NAMES_FILE')
        p, stand, _ = self.f.check()
        found = sorted((x.line, x.code) for x in stand if x.file == 'notes.txt')
        self.assertEqual(found, [(1, 'CK-HYG-001'), (2, 'CK-HYG-002'), (4, 'CK-HYG-003')])
        text = '\n'.join(x.text() for x in stand)
        self.assertNotIn(mail, text)
        self.assertNotIn('zeta-7', text)


class AgentTools(Base):
    def mcp(self, *messages):
        from checkli.mcp import serve
        out = io.StringIO()
        serve(self.f.dir, io.StringIO(''.join(json.dumps(m) + '\n' for m in messages)), out)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def test_7C6_mcp_answers_initialize_lists_its_tools_and_calls_them(self):
        replies = self.mcp(
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18'}},
            {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
            {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'checkli_next', 'arguments': {}}},
            {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'checkli_show', 'arguments': {'number': '1.C2'}}},
            {'jsonrpc': '2.0', 'id': 5, 'method': 'tools/call', 'params': {'name': 'checkli_show', 'arguments': {'number': '9.C9'}}},
            {'jsonrpc': '2.0', 'id': 6, 'method': 'no/such'})
        self.assertEqual([r['id'] for r in replies], [1, 2, 3, 4, 5, 6])   # the notification gets no answer
        self.assertEqual(replies[0]['result']['serverInfo']['name'], 'checkli')
        names = {t['name'] for t in replies[1]['result']['tools']}
        self.assertEqual(names, {'checkli_check', 'checkli_next', 'checkli_show', 'checkli_status', 'checkli_explain',
                                 'checkli_kinds', 'checkli_model', 'checkli_entity', 'checkli_search', 'checkli_write'})
        self.assertNotIn('record', ' '.join(names))
        self.assertEqual([c['id'] for c in replies[2]['result']['structuredContent']['next']], ['1.C2'])
        self.assertEqual(replies[3]['result']['structuredContent']['approval'], 'current')
        self.assertTrue(replies[4]['result']['isError'])
        self.assertEqual(replies[5]['error']['code'], -32601)

    def test_7C6_mcp_check_gives_each_problem_a_fix(self):
        self.f.replace('spec/caps.csv', 'other,no,1.C2', 'other,no,1.C9')
        r = self.mcp({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'checkli_check', 'arguments': {}}})
        problem = r[0]['result']['structuredContent']['problems'][0]
        self.assertEqual(problem['code'], 'CK-MOD-006')
        self.assertTrue(problem['fix'])

    def test_7C7_every_code_the_checks_use_is_explained(self):
        import re
        from checkli.codes import CODES
        source = slurp(os.path.join(REPO, 'checkli', 'core.py'))
        used = set(re.findall(r"'(CK-[A-Z]{3}-\d{3})'", source))
        self.assertTrue(used)
        self.assertEqual(sorted(used - set(CODES)), [])
        code, out = self.f.run('explain', 'ck-rec-002')
        self.assertIn('fix:', out)
        code, out = self.f.run('check', '--format', 'json')
        self.assertEqual(code, 0)

    def test_7C8_the_guide_names_every_tool_and_the_common_agents(self):
        from checkli.mcp import TOOLS
        guide = slurp(os.path.join(REPO, 'docs', 'agents.md'))
        for t in TOOLS:
            self.assertIn(t['name'], guide)
        for agent in ('Claude Code', 'Codex', 'Cursor', 'VS Code'):
            self.assertIn(agent, guide)


class Adoption(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='checkli-init-')
        self.addCleanup(shutil.rmtree, self.dir)

    def test_9C4_init_starts_a_project_that_passes_and_overwrites_nothing(self):
        with open(os.path.join(self.dir, 'AGENTS.md'), 'w') as f:
            f.write('# Ours\n\nOur own rules.\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(['-C', self.dir, 'init', '--ci', 'github'])
        for rel in ('.checkli/config.toml', '.checkli/spec/README.md', '.checkli/spec/start.md', '.checkli/records.jsonl',
                    '.checkli/packages.csv', '.github/workflows/checkli.yml'):
            self.assertTrue(os.path.exists(os.path.join(self.dir, rel)), rel)
        agents = slurp(os.path.join(self.dir, 'AGENTS.md'))
        self.assertTrue(agents.startswith('# Ours\n\nOur own rules.'))
        self.assertIn('Build only a change whose status is `approved`', agents)
        p = core.Project(self.dir)
        self.assertEqual([x.text() for x in core.run_checks(p)[0]], [])
        start = os.path.join(self.dir, '.checkli/spec/start.md')
        with open(start, encoding='utf-8') as f:
            before = f.read()
        with open(start, 'a') as f:
            f.write('\nours\n')
        with contextlib.redirect_stdout(io.StringIO()) as again:
            main(['-C', self.dir, 'init'])
        self.assertIn('kept  .checkli/spec/start.md', again.getvalue())
        with open(start, encoding='utf-8') as f:
            self.assertEqual(f.read(), before + '\nours\n')

    def test_9C5_the_action_runs_checkli_check(self):
        action = slurp(os.path.join(REPO, 'action.yml'))
        self.assertIn('using: composite', action)
        self.assertIn('python3 -m checkli -C "$CHECKLI_PROJECT" "$CHECKLI_COMMAND" $ARGS', action)
        self.assertIn('ARGS="--format github"', action)
        self.assertIn('case "$CHECKLI_COMMAND" in check|build)', action)

    def test_9C6_the_pre_commit_hook(self):
        hooks = slurp(os.path.join(REPO, '.pre-commit-hooks.yaml'))
        self.assertIn('id: checkli', hooks)
        self.assertIn('entry: checkli check', hooks)
        self.assertIn('pass_filenames: false', hooks)

    def test_9C7_the_formats_page_covers_every_column_and_block(self):
        from checkli.render import RENDER
        page = slurp(os.path.join(REPO, 'docs', 'format.md'))
        for col in core.RECORD_COLS:
            self.assertIn(f'`{col}`', page)
        for kind in RENDER:
            self.assertIn(kind, page)
        for key in ('files', 'id', 'columns', 'statuses', 'records', 'roles', 'packages', 'allow_mail', 'skip',
                    'values', 'pattern', 'refs', 'many', 'required', 'answer', 'CHECKLI_NAMES_FILE'):
            self.assertIn(key, page)


META = {
    'roles.csv': 'key,role,description\nowner,Owner,decides\nbuilder,Builder,builds\nreviewer,Reviewer,reviews\n',
    'goals.csv': 'key,goal,parent,owner,why\nfast,Be fast,,owner,people wait\nfast-search,Search fast,fast,owner,x\n',
    'areas.csv': 'key,name,depth,owner,spec\nsearch,Search,deep,owner,spec/one.md#11-something\n',
    'capabilities.csv': 'key,area,capability,goal,owner,status,changes,spec\n'
                        'type-ahead,search,Results while typing,fast-search,owner,no,1.C2,spec/one.md\n',
    'processes.csv': 'key,process,parent,level,order,owner,capabilities,spec\n'
                     'find,Find something,,1,1,owner,,spec/one.md\ntype,Type a word,find,2,1,builder,type-ahead,spec/one.md\n',
    'components.csv': 'key,component,kind,owner,status,code\nweb,The web app,app,owner,active,spec\napi,The API,service,owner,active,\n',
    'contracts.csv': 'key,contract,kind,provider,consumers,version,definition,owner,status,changes,spec\n'
                     'search-api,The search API,api,api,web,2,spec/one.md,owner,active,1.C2,spec/one.md\n',
    'responsibilities.csv': 'item,role,raci\nprocess:type,reviewer,C\ncontract:search-api,builder,R\n',
    'scope.csv': 'key,scope,why\n',
}


class MetaModel(Base):
    def setUp(self):
        super().setUp()
        for name, text in META.items():
            self.f.write(f'model/{name}', text)
        self.f.write('checkli.toml', self.f.read('checkli.toml') + '\n[model]\ndir = "model"\n')

    def test_4C8_the_meta_model_is_read_and_checked(self):
        p, stand, _ = self.f.check()
        self.assertEqual([x.text() for x in stand], [])
        self.assertEqual(sorted(k for k, v in p.model.by_kind.items() if v),
                         ['Capability', 'Component', 'Contract', 'Goal', 'Process', 'Role'])
        self.assertEqual(p.model.get('Capability', 'search').get('level'), 1)          # an area: a capability of level 1
        self.assertEqual(p.model.get('Process', 'type').meta['consulted'], ['reviewer'])
        self.f.replace('model/areas.csv', 'deep', 'bottomless')
        self.assertIn('CK-MOD-004', self.f.codes())

    def test_4C9_one_owner_from_the_roles_and_raci_for_the_rest(self):
        self.f.replace('model/goals.csv', 'fast,Be fast,,owner', 'fast,Be fast,,someone')
        self.f.replace('model/responsibilities.csv', 'process:type,reviewer,C', 'process:type,builder,R\nprocess:nothing,owner,I\nprocess:type,reviewer,A')
        codes = self.f.codes()
        self.assertIn('CK-MOD-009', codes)    # someone is no role
        self.assertIn('CK-META-004', codes)   # the builder owns process:type already
        self.assertIn('CK-META-003', codes)   # no process "nothing"
        self.assertIn('CK-MOD-004', codes)    # A is the owner's, not a responsibility

    def test_4C10_a_contract_has_a_provider_consumers_and_a_definition(self):
        self.f.replace('model/contracts.csv', 'api,api,web,2,spec/one.md', 'api,phone,,2,spec/gone.md')
        codes = self.f.codes()
        for c in ('CK-MOD-009', 'CK-META-005', 'CK-MOD-014'):
            self.assertIn(c, codes)

    def test_4C11_processes_in_levels_and_a_step_needs_a_capability(self):
        self.f.replace('model/processes.csv', 'type,Type a word,find,2,1,builder,type-ahead', 'type,Type a word,find,3,1,builder,')
        codes = self.f.codes()
        self.assertIn('CK-META-001', codes)
        self.assertIn('CK-META-007', codes)
        self.f.replace('model/processes.csv', 'find,Find something,,1', 'find,Find something,type,1')
        self.assertIn('CK-META-002', self.f.codes())

    def test_4C12_every_capability_serves_a_goal_and_every_goal_is_served(self):
        self.f.replace('model/capabilities.csv', 'fast-search,owner', ',owner')
        codes = self.f.codes()
        self.assertIn('CK-META-008', codes)
        self.assertIn('CK-META-009', codes)   # fast-search is served by nothing now

    def test_6C9_build_writes_the_ui_and_every_resource_it_reads(self):
        self.f.replace('model/goals.csv', 'Be fast', 'Be <b>fast</b>')
        out = os.path.join(self.f.dir, 'dist')
        code, said = self.f.run('build', '--out', out)
        for page in ('index.html', 'app.js', 'lib.js', 'style.css', 'checkli.json', '.nojekyll', 'api/v1/index.json',
                     'api/v1/goals.json', 'api/v1/goals/fast.json', 'api/v1/capabilities.json', 'api/v1/processes.json',
                     'api/v1/contracts.json', 'api/v1/components.json', 'api/v1/roles.json', 'api/v1/changes.json',
                     'api/v1/changes/1.C1.json', 'api/v1/records.json', 'api/v1/problems.json', 'api/v1/packages.json',
                     'api/v1/pages.json', 'api/v1/pages/spec/one.json', 'api/v1/search-index.json', 'api/v1/schemas/Goal.json'):
            self.assertTrue(os.path.exists(os.path.join(out, page)), page)
        goal = json.loads(self.f.read('dist/api/v1/goals/fast.json'))
        self.assertEqual(goal['metadata']['name'], 'Be <b>fast</b>')          # data stays data: the UI escapes it
        self.assertEqual(goal['relations']['in'][0]['key'], 'fast-search')
        self.assertIn('<script type="module" src="app.js">', self.f.read('dist/index.html'))
        self.assertEqual(json.loads(self.f.read('dist/checkli.json'))['model']['contracts'][0]['metadata']['key'], 'search-api')
        page = json.loads(self.f.read('dist/api/v1/pages/spec/one.json'))
        self.assertIn('<h2 id="11-something">', page['html'])

    def test_6C10_serve_answers_the_api_live_and_reads_a_changed_file(self):
        import threading
        import time
        import urllib.request
        from checkli.web import server
        httpd = server(self.f.dir, '127.0.0.1', 0)
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        base = f'http://127.0.0.1:{httpd.server_address[1]}'
        with urllib.request.urlopen(base + '/api/v1/goals.json') as r:
            self.assertIn('Be fast', r.read().decode())
        with urllib.request.urlopen(base + '/') as r:
            self.assertIn("script-src 'self'", r.headers['Content-Security-Policy'])
        time.sleep(0.05)
        self.f.replace('model/goals.csv', 'Be fast', 'Be quicker')
        os.utime(os.path.join(self.f.dir, 'model/goals.csv'), (time.time() + 5, time.time() + 5))
        with urllib.request.urlopen(base + '/api/v1/goals.json') as r:
            self.assertIn('Be quicker', r.read().decode())

    def test_6C11_diagrams_are_written_from_the_model(self):
        import shutil as sh
        import subprocess
        if not sh.which('node'):
            self.skipTest('node is not installed')
        lib = os.path.join(REPO, 'checkli', 'ui', 'lib.js')
        script = (f"import('{lib}').then(l => {{"
                  "const p = (k, n, parent, order) => ({metadata: {key: k, name: n}, spec: {parent, order}});"
                  "const procs = [p('type', 'Type a word', 'find', 1), p('show', 'Show \"results\"', 'find', 2)];"
                  "console.log(l.processFlow(procs, () => []));"
                  "console.log(l.contractMap([{metadata: {name: 'The search API'}, spec: {provider: 'api', consumers: ['web']}}], {api: 'The API'}));"
                  "})")
        out = subprocess.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, check=True).stdout
        self.assertIn('s_type["Type a word"]', out)
        self.assertIn('s_type --> s_show', out)
        self.assertIn('#quot;results#quot;', out)
        self.assertIn('c_api -->|"The search API"| c_web', out)


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='checkli-folder-')
        self.addCleanup(shutil.rmtree, self.dir)

    def test_9C9_the_checkli_folder_is_found_from_below_and_a_root_config_still_works(self):
        with contextlib.redirect_stdout(io.StringIO()):
            main(['-C', self.dir, 'init'])
        deep = os.path.join(self.dir, 'src', 'deep')
        os.makedirs(deep)
        p = core.Project(deep)
        self.assertEqual((os.path.realpath(p.root), p.config_file), (os.path.realpath(self.dir), '.checkli/config.toml'))
        f = Fixture()
        self.addCleanup(shutil.rmtree, f.dir)
        self.assertEqual(core.Project(f.dir).config_file, 'checkli.toml')

    def test_9C10_init_writes_the_meta_model_and_a_pages_workflow(self):
        with contextlib.redirect_stdout(io.StringIO()):
            main(['-C', self.dir, 'init', '--pages'])
        for name in ('roles', 'goals', 'capabilities', 'processes', 'components', 'contracts'):
            self.assertTrue(os.listdir(os.path.join(self.dir, '.checkli', 'model', name)), name)
        with open(os.path.join(self.dir, '.github/workflows/checkli-pages.yml'), encoding='utf-8') as f:
            wf = f.read()
        self.assertIn('command: build', wf)
        self.assertIn('actions/deploy-pages', wf)
        p = core.Project(self.dir)
        self.assertEqual([x.text() for x in core.run_checks(p)[0]], [])
        self.assertTrue(all(p.model.all(k) for k in ('Goal', 'Capability', 'Process', 'Contract', 'Role')))


class Itself(unittest.TestCase):
    def test_checkli_passes_its_own_check(self):
        p = core.Project(REPO)
        stand, held = core.run_checks(p)
        self.assertEqual([x.text() for x in stand], [])
        self.assertGreater(len(p.changes), 40)


if __name__ == '__main__':
    unittest.main()
