"""Render the additional reader examples on GitHub Pages."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- task-example:start -->'
END = '<!-- task-example:end -->'


def figure(spec):
    caption = f'<figcaption>{escape(spec["caption"])}</figcaption>'
    if 'headers' in spec:
        columns = ''.join(f'<th scope="col">{escape(value)}</th>' for value in spec['headers'])
        rows = []
        for key, *values in spec['rows']:
            if len(values) + 1 != len(spec['headers']):
                raise ValueError('Example table has an inconsistent column count')
            cells = ''.join(f'<td>{escape(value)}</td>' for value in values)
            rows.append(f'<tr><th scope="row">{escape(key)}</th>{cells}</tr>')
        content = (f'<div class="example-table"><table aria-label="{escape(spec["caption"])}">'
                   f'<thead><tr>{columns}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    elif 'steps' in spec:
        steps = ''.join(f'<li><strong>{escape(label)}</strong><span>{escape(value)}</span></li>'
                        for label, value in spec['steps'])
        content = f'<ol class="example-flow">{steps}</ol>'
    elif 'trees' in spec:
        trees = ''.join(f'<div><strong>{escape(label)}</strong><pre>{escape(tree)}</pre></div>'
                        for label, tree in spec['trees'])
        content = f'<div class="example-trees">{trees}</div>'
    else:
        raise ValueError('Unknown reader example figure')
    return f'<figure>{content}{caption}</figure>'


def details(spec, opened):
    opening = ' open' if opened else ''
    sample = f'<p>{escape(spec["example"])}</p>'
    visual = figure(spec['figure']) if 'figure' in spec else ''
    connection = f'<p>{escape(spec["connection"])}</p>'
    return (f'\n{START}\n<details class="task-example"{opening}>\n'
            f'<summary>Example: {escape(spec["title"])}</summary>\n'
            f'<div class="example-content">{sample}{visual}{connection}</div>\n'
            f'</details>\n{END}\n')


def render(page, examples, tasks):
    if set(examples) != {task['id'] for task in tasks} or len(tasks) != 15:
        raise ValueError('Reader examples must cover the 15 published tasks')
    for task in tasks:
        slug = task['id'].split('/')[-1]
        pattern = rf'(<article id="{re.escape(slug)}">)(.*?)(</article>)'
        match = re.search(pattern, page, re.DOTALL)
        if not match:
            raise ValueError(f'Cannot locate task {slug} in the catalogue')
        lead, body, close = match.groups()
        original = re.sub(rf'\s*{re.escape(START)}.*?{re.escape(END)}\s*', '', body, flags=re.DOTALL)
        sample = details(examples[task['id']], opened=slug == 'chowla-residue-sumsets')
        page = page[:match.start()] + lead + original + sample + close + page[match.end():]
    return page


def main():
    source = ROOT / 'scripts/task_examples.json'
    examples = json.loads(source.read_text(encoding='utf-8'))
    tasks = json.loads((ROOT / 'tasks/manifest.json').read_text(encoding='utf-8'))['tasks']
    path = ROOT / 'docs/index.html'
    path.write_text(render(path.read_text(encoding='utf-8'), examples, tasks), encoding='utf-8')


if __name__ == '__main__':
    main()
