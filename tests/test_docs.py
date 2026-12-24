'''Checks the documentation: links, code blocks and the programs in the tutorials.'''

import ast
import re
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / 'README.md', ROOT / 'examples' / 'README.md', *sorted((ROOT / 'docs').rglob('*.md'))]
TUTORIALS = sorted((ROOT / 'docs' / 'tutorials').glob('*/*.md'))
REPOSITORY = 'https://github.com/HungerNet/C2E/blob/main/'

_CODE = re.compile(r'^```(\w*)\n(.*?)^```$', re.MULTILINE | re.DOTALL)


def read(path):
    return path.read_text(encoding='utf-8')


def name(path):
    return path.relative_to(ROOT).as_posix()


def anchors(path):
    '''The #anchors that GitHub makes for a page's headings.'''
    headings = re.findall(r'^#+ (.+)$', _CODE.sub('', read(path)), re.MULTILINE)
    return {re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-') for heading in headings}


@pytest.mark.parametrize('page', PAGES, ids=name)
def test_links_lead_somewhere(page):
    for link in re.findall(r'\]\(([^)\s]+)\)', _CODE.sub('', read(page))):
        if link.startswith(REPOSITORY):
            path, target = link[len(REPOSITORY):], ROOT
        elif '://' in link:
            continue
        else:
            path, target = link, page.parent
        path, _, anchor = path.partition('#')
        target = (target / path).resolve() if path else page
        assert target.exists(), link
        if anchor:
            assert anchor in anchors(target), link


@pytest.mark.parametrize('page', PAGES, ids=name)
def test_python_blocks_are_valid(page):
    for language, code in _CODE.findall(read(page)):
        if language == 'python':
            compile(textwrap.dedent(code), name(page), 'exec', ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)


@pytest.mark.parametrize('page', TUTORIALS, ids=name)
def test_tutorials_show_the_examples(page):
    number = page.name[:2]
    examples = [
        path for path in (ROOT / 'examples').rglob('*.py')
        if number in (path.name[:2], path.parent.name[:2])
    ]
    assert examples
    blocks = [code for _, code in _CODE.findall(read(page))]
    for path in examples:
        program = read(path).split("\n'''\n", 1)[1]  # without the opening docstring
        assert program.strip() + '\n' in blocks, f'{name(page)} differs from {name(path)}'
