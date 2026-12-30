import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from jsonschema import Draft202012Validator
import yaml


# Frozen exposure lists from settings, Git links and plugin manifests; never
# derive candidate roots or the choice of canonical pin from catalog.json.
PI = ('pi/power-dev@612e9e5d726c5d08fcf69e899d17741e5cbe86b2',
      'pi/game-dev@75664ad589d0bb346d72bfe5f15ed643c5df344a')
CLAUDE = ('claude/power-dev@6676c78db9b15fff0c658632a9743686d25ef48b',
          'claude/game-dev@e8b1a9980146b42ac0f6dec7f65e854bfa7a8242')
PLUGINS = ('plugins/frontend-design/skills', 'plugins/claude-md-management/skills')
GAME = ('skills', 'router')
# Twelve other directories in this Claude gitlink have no exposed skill link.
CLAUDE_GAME = set('''
    audio-design bevy-ecs camera-systems card-game create-game-assets dialogue-systems
    fps-shooter game-ai game-feel game-jam game-ui-ux godot-2d-movement
    godot-3d-essentials godot-animation godot-audio godot-csharp godot-export
    godot-gdscript godot-multiplayer godot-nodes-scenes godot-physics godot-resources
    godot-shaders godot-signals-groups godot-tilemap godot-ui-control input-systems
    itch-publish level-design love2d-core performance-optimization
    phaser-arcade-physics phaser-core physics-tuning pixijs-rendering platformer
    procedural-gen prototype-fast puzzle pygame-core roblox-datastores roblox-luau
    roguelike router rpg save-systems shader-programming steam-publish survival-crafting
    threejs-gltf-loading threejs-materials-lighting threejs-scene-setup tower-defense
    unity-animation unity-build-pipeline unity-csharp-scripting unity-input-system
    unity-navmesh unity-physics unity-scriptableobjects unity-tilemap-2d
    unreal-behavior-trees unreal-blueprints unreal-cpp-gameplay unreal-enhanced-input
    unreal-niagara unreal-packaging visual-novel
'''.split())
OFFICIAL = 'anthropics/claude-plugins-official@ed404106fcd80ba98ecb7c851e531dcb626d13b7'
BUNDLES = {
    'nicobailon/pi-subagents': 'npm:pi-subagents@0.90.0',
    'ZachDreamZ/pi-ultra-compact': 'npm:pi-ultra-compact@1.3.0',
}
SOURCES = [
    (PI, 'obra/superpowers@522986dabe61efd8bee711a6ffe30df679cf6195', ('skills',)),
    (PI, 'DietrichGebert/ponytail@4b36f09c2754e7663f93afe1ee8b79b684e59356', ('skills',)),
    (PI, 'anthropics/claude-plugins-official@c976f697a0dd0ea98e9836908c6954f490674239', PLUGINS),
    (PI, 'nextlevelbuilder/ui-ux-pro-max-skill@24355cfcc5296872bd9ebda9fe523f8b92230075', ('.claude/skills',)),
    (PI, 'nicobailon/pi-subagents@f8248a7d0851df3dec8313764bd0be89d261003d', ('skills',)),
    (PI, 'ZachDreamZ/pi-ultra-compact@4e50bca9396e8702deaf55b5c2df4686f7bb4850', ('skills',)),
    (PI[1:], 'gamedev-skills/awesome-gamedev-agent-skills@c6ca6c41c839b68319ffc08430b99ab768debc32', GAME),
    (PI[1:], 'M4jor-Tom/claude-ontology-skill@83580144b48276d69b71a69a70a77ece0448e939', ('skills',)),
    (CLAUDE, 'ayghri/i-have-adhd@1ecea1993b7fce257ffbd686c070948b5e07eda6', ('skills',)),
    (CLAUDE, 'thedotmack/claude-mem@7bfc40162770570f623240c220384ff74294185a', ('plugin/skills',)),
    (CLAUDE, 'Egonex-AI/Understand-Anything@6ae71878beb50226a1e4b7e2f52ac6468c86f74b', ('understand-anything-plugin/skills',)),
    ((), 'cursor/plugins@af458a9b16b38f5777f6961c27cd628910380dfa', ('pstack/skills',)),
]
ALTERNATIVES = [
    (CLAUDE, 'obra/superpowers@b36e0829c6d0140e93cfef2ca599b1b07d4a7797', ('skills',)),
    (CLAUDE, 'DietrichGebert/ponytail@bc9ee949d5f439e8b9f3bb92c6d6d3d1e6ebd324', ('skills',)),
    (CLAUDE, OFFICIAL, PLUGINS),
    (CLAUDE, 'nextlevelbuilder/ui-ux-pro-max-skill@1307d97a72e6c1cda572cb65471ae5ce82995218', ('.claude/skills',)),
    (CLAUDE[1:], 'gamedev-skills/awesome-gamedev-agent-skills@2ee85183666929223cc8b1bdb53da5e7d3fb4804', GAME),
    (CLAUDE[1:], 'M4jor-Tom/claude-ontology-skill@13bfe0ce8c46fbd3d77e9faf94ebeb6ba4f5bab3', ('skills/ontology',)),
]
LOCAL = {
    'bootstrap': 'sha256-Yl1xYtvbGCJ/Uy9P5EGYuY4ld6HvOnj9P3P74yDxpzg=',
    'context7': 'sha256-dnVgz0OYNTcFykvNzf+PP/nBWXlAaiDt5gWXOpSYHcs=',
    'game-from-ontology': 'sha256-66YgXkNd4Vsvc8jk6Haa2QhQbtu/MSMAif9roU8hzeQ=',
    'graphify': 'sha256-KHv70Lq04qM6zj2eJvY3K9iJuLvB7hwJFXcObvSzMqA=',
    'llm-council': 'sha256-J0ahuY0iy0kjGcUZxTmvnlwNBdOdWoGL2nT37+TuQp8=',
    'markitdown': 'sha256-3kzlu3kEoRm4BvZKRwnlk1ZYu5Y+MCf2ar1+nCcd6xs=',
    'playwright-cli': 'sha256-SxAMum7mLmnzrpAHi1NisjJGofj9jvY/0JuRu+TO/Uw=',
}


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError('duplicate JSON key')
    return dict(pairs)


def load(name):
    return json.loads(Path(name).read_text(), object_pairs_hook=unique)


def check_skill(root, path, name):
    if Path(path).is_absolute() or '..' in Path(path).parts:
        raise ValueError(path)
    directory = root
    for component in Path(path).parts:
        directory /= component
        if directory.is_symlink():
            raise ValueError(directory)
    marker = directory / 'SKILL.md'
    for entry in directory.rglob('*'):
        if entry.is_symlink() or entry.name in ('.git', '.DS_Store'):
            raise ValueError(entry)
        if entry.name.lower() == 'skill.md' and entry != marker:
            raise ValueError(f'nested skill: {entry}')
    text = marker.read_text()
    if not text.startswith('---\n') or '\n---\n' not in text:
        raise ValueError(directory)
    meta = yaml.safe_load(text[4:].split('\n---\n', 1)[0])
    description = meta.get('description')
    if meta.get('name') != name or not isinstance(description, str) or not description.strip():
        raise ValueError(directory)


class CatalogTest(unittest.TestCase):
    def test_inventory(self):
        catalog = load('catalog.json')
        rows = load('inventory.json')
        schema = load('catalog.schema.json')
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(catalog)
        actual = {}
        for row in rows:
            self.assertNotIn(row['candidate'], actual)
            self.assertIn(set(row), ({'candidate', 'id'}, {'candidate', 'excluded'}))
            if 'excluded' in row:
                self.assertIsInstance(row['excluded'], str)
                self.assertIn('MCP', row['excluded'])
            else:
                self.assertIn(row['id'], catalog)
            actual[row['candidate']] = row.get('id')
        self.assertEqual(set(catalog), set(actual.values()) - {None})
        self.assertTrue({'graphify', 'context7', 'playwright-cli', 'poteto-mode',
                         'ontology', 'router', 'game-from-ontology'} <= set(catalog))

        expected = {}
        for origin in PI + CLAUDE:
            for name in ('graphify', 'llm-council', 'markitdown', 'playwright-cli'):
                expected[f'{origin}:skills/{name}'] = name
        for origin in PI:
            expected[f'{origin}:skills/context7'] = 'context7'
        for origin in CLAUDE:
            expected[f'{origin}:vendor/claude-code-setup/templates/skills/bootstrap'] = 'bootstrap'
            for plugin in ('github', 'playwright'):
                expected[f'{origin}:{OFFICIAL}:external_plugins/{plugin}'] = None
        expected[f'{CLAUDE[1]}:skills/game-from-ontology'] = 'game-from-ontology'

        canonical = set(LOCAL)
        for source in SOURCES + ALTERNATIVES:
            profiles, pin, roots = source
            repo, rev = pin.split('@')
            url = f'https://github.com/{repo}/archive/{rev}.tar.gz'
            archive = json.loads(subprocess.check_output([
                'nix', 'store', 'prefetch-file', '--name', 'source', '--json', '--unpack', url]))
            root = Path(archive['storePath'])
            for folder in roots:
                files = list((root / folder).rglob('SKILL.md'))
                self.assertTrue(files, (pin, folder))
                for file in files:
                    name = file.parent.name
                    if profiles == CLAUDE[1:] and roots == GAME and name not in CLAUDE_GAME:
                        continue
                    path = str(file.parent.relative_to(root))
                    for origin in profiles or ('',):
                        key = ':'.join(filter(None, (origin, BUNDLES.get(repo, pin), path)))
                        expected[key] = name
                    if source in SOURCES:
                        self.assertNotIn(name, canonical)
                        canonical.add(name)
                        entry = catalog[name]
                        self.assertEqual((entry['repo'], entry['rev'], entry['path'], entry['hash']),
                                         (repo, rev, path, archive['hash']), name)
                        if repo in BUNDLES:
                            self.assertEqual(entry['collection'], 'npm')
                            self.assertIn(BUNDLES[repo], entry['requires'])
                        check_skill(root, path, name)
        self.assertEqual(set(catalog), canonical)
        self.assertEqual(set(actual), set(expected))
        self.assertEqual(actual, expected)

    def test_required_capabilities(self):
        catalog = load('catalog.json')
        required = {
            'bootstrap': {'cli:jq', 'cli:git', 'cli:gh'},
            'how': {'subagents'},
            'maintain-verification-skill': {'subagents'},
            'show-me-your-work': {'subagents', 'skill:poteto-mode', 'skill:unslop'},
            'teach': {'skill:how', 'skill:why', 'skill:unslop'},
            'interrogate': {'skill:arena', 'skill:in-your-own-words'},
        }
        for name, capabilities in required.items():
            with self.subTest(skill=name):
                self.assertLessEqual(capabilities, set(catalog[name]['requires']))

    def test_local_sources(self):
        catalog = load('catalog.json')
        self.assertEqual({p.name for p in Path('skills').iterdir()}, set(LOCAL))
        for name, digest in LOCAL.items():
            path = catalog[name]['local']
            self.assertEqual(path, f'skills/{name}')
            check_skill(Path('.'), path, name)
            actual = subprocess.check_output(['nix', 'hash', 'path', path], text=True)
            self.assertEqual(actual.strip(), digest, name)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"skill":{"id":1,"id":2}}', object_pairs_hook=unique)

    def test_invalid_sources(self):
        validator = Draft202012Validator(load('catalog.schema.json'))
        entries = load('catalog.json')
        local, remote = entries['context7'], entries['router']
        for path in ('../escape', '/absolute', 'x/../../a', 'a//b', './a', 'a\\b', 'a/..'):
            self.assertFalse(validator.is_valid({'x': dict(local, local=path)}))
            self.assertFalse(validator.is_valid({'x': dict(remote, path=path)}))
        for bad in (local | remote, dict(remote, rev='main'), dict(remote, hash='abc'),
                    dict(local, repo='other/repo'), {'collection': 'x', 'requires': []}):
            self.assertFalse(validator.is_valid({'x': bad}))

    def test_invalid_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / 'x'
            directory.mkdir()
            marker = directory / 'SKILL.md'
            for name, description in [('x', '"  "'), ('x', ''), ('wrong', 'ok')]:
                marker.write_text(f'---\nname: {name}\ndescription: {description}\n---\n')
                with self.assertRaises(ValueError):
                    check_skill(root, 'x', 'x')
            marker.write_text('---\nname: x\ndescription: ok\n---\n')
            check_skill(root, 'x', 'x')
            for target in ('../outside', 'link'):
                link = directory / 'link'
                link.symlink_to(target)
                with self.assertRaises(ValueError):
                    check_skill(root, 'x', 'x')
                link.unlink()
