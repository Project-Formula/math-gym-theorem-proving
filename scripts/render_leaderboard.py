"""Render the public leaderboard from its versioned task-level results."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'docs/leaderboard'
REPOSITORY = 'https://github.com/Project-Formula/math-gym-theorem-proving'
CATALOG = f'{REPOSITORY}/tree/main/tasks/public'
BENCHMARKS = 'https://project-formula.github.io/math-gym-lean-pages/benchmarks/index.html'
FIELDS = {
    'combinatorics': 'Combinatorics',
    'optimization': 'Optimization',
    'probability': 'Probability',
    'theoretical-computer-science': 'Theoretical computer science',
}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def render():
    manifest = load(ROOT / 'tasks/manifest.json')
    data = load(DIRECTORY / 'results.json')
    tasks = manifest['tasks']
    task_ids = {row['id'] for row in tasks}
    models = data['models']
    model_ids = [model['id'] for model in models]
    rows = {row['task_id']: row['outcomes'] for row in data['results']}
    if (data['benchmark'] != manifest['id'] or data['points_per_task'] != 100
            or len(tasks) != 15 or len(task_ids) != len(tasks)
            or set(rows) != task_ids or len(rows) != len(data['results'])
            or len(set(model_ids)) != len(models) or not models):
        raise ValueError('Leaderboard data does not match the benchmark manifest')
    for outcomes in rows.values():
        if set(outcomes) != set(model_ids) or set(outcomes.values()) - {'accepted', 'no_submission'}:
            raise ValueError('Each task must have one valid outcome per model')
    totals = {model: sum(values[model] == 'accepted' for values in rows.values()) for model in model_ids}
    models = sorted(models, key=lambda model: -totals[model['id']])
    task_count = len(tasks)
    points = data['points_per_task']

    summary = []
    for model in models:
        solved = totals[model['id']]
        summary.append(
            f'<tr><th scope="row">{escape(model["label"])}</th>'
            f'<td>{solved}/{task_count}</td><td>{solved * points:,}/{task_count * points:,}</td>'
            f'<td>{solved / task_count:.1%}</td></tr>'
        )

    matrix = []
    for domain, label in FIELDS.items():
        matrix.append('<tbody>')
        matrix.append(f'<tr class="field"><th scope="rowgroup" colspan="{len(models) + 1}">{label}</th></tr>')
        for task in tasks:
            field, _ = task['id'].split('/')
            if field != domain:
                continue
            scores = []
            for model in models:
                if rows[task['id']][model['id']] == 'accepted':
                    scores.append('<td class="accepted">100</td>')
                else:
                    scores.append('<td>0</td>')
            title = escape(task['title'])
            task_url = f'{CATALOG}/{escape(task["id"])}'
            matrix.append(f'<tr><th scope="row"><a href="{task_url}">{title}</a></th>{"".join(scores)}</tr>')
        matrix.append('</tbody>')
    headers = ''.join(f'<th scope="col">{escape(model["label"])}</th>' for model in models)
    release_url = f'{REPOSITORY}/releases/tag/{escape(data["task_release"])}'
    summary_html = '\n'.join(summary)
    matrix_html = '\n'.join(matrix)
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="Verified model results on the 15 official Math Gym theorem-proving tasks.">
  <title>Leaderboard · Math Gym Theorem Proving</title>
  <link rel="stylesheet" href="../theme.css">
  <link rel="stylesheet" href="style.css?v=2">
</head>
<body class="site">
<header class="masthead">
  <nav class="wrap nav" aria-label="Benchmark navigation">
    <a class="brand" href="{BENCHMARKS}" aria-label="Math Gym, all benchmarks">Math Gym</a>
    <div class="nav-links">
      <a href="../">Benchmark overview</a>
      <a href="{CATALOG}">Task catalog</a>
      <a href="{REPOSITORY}/blob/main/eval/README.md">Evaluation guide</a>
    </div>
  </nav>
</header>
<main>
  <header class="intro intro--compact">
    <div class="wrap">
      <h1>Theorem Proving Leaderboard</h1>
      <p>One scored attempt per model on each of the {task_count} official Lean 4 tasks.</p>
    </div>
  </header>
  <section class="wrap result-section" id="leaderboards" aria-labelledby="overall">
    <h2 id="overall">Overall results</h2>
    <div class="table-scroll" role="region" aria-labelledby="overall" tabindex="0">
      <table class="summary">
        <thead><tr><th scope="col">Model version</th><th scope="col">Problems solved</th>
          <th scope="col">Score</th><th scope="col">Solve rate</th></tr></thead>
        <tbody>
{summary_html}
        </tbody>
      </table>
    </div>
  </section>
  <section class="wrap result-section" id="tasks" aria-labelledby="by-task">
    <h2 id="by-task">Results by problem</h2>
    <p class="note">100 points for an independently accepted proof. A completed run without a submission earns 0.</p>
    <div class="table-scroll" role="region" aria-labelledby="by-task" tabindex="0">
      <table class="tasks">
        <thead><tr><th scope="col">Problem</th>{headers}</tr></thead>
{matrix_html}
      </table>
    </div>
  </section>
</main>
<footer class="wrap footer">
  <a href="{release_url}">Frozen task release {escape(data["task_release"])}</a>
  <a href="results.json">Task-level data (JSON)</a>
</footer>
</body>
</html>
'''


if __name__ == '__main__':
    (DIRECTORY / 'index.html').write_text(render(), encoding='utf-8')
