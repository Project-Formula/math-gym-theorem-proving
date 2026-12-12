"""One-time networked cache preparation; never run inside a model tool session."""
import json
import subprocess
from pathlib import Path

from harness.lean_tasks.package import SUITE


def checkout_dependencies(lock_path: Path, root: Path) -> dict:
    lock = json.loads(lock_path.read_text())
    root.mkdir(parents=True, exist_ok=True)
    for package in lock['packages']:
        path = root/package['name']
        path.mkdir(parents=True, exist_ok=True)
        if not (path/'.git').exists():
            subprocess.run(['git', 'init', str(path)], check=True)
            subprocess.run(['git', '-C', str(path), 'remote', 'add', 'origin', package['url']], check=True)
            subprocess.run(['git', '-C', str(path), 'fetch', '--depth=1', 'origin', package['rev']], check=True)
            subprocess.run(['git', '-C', str(path), 'checkout', '--detach', 'FETCH_HEAD'], check=True)
        actual = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
        if actual != package['rev']:
            raise ValueError('refuse to alter an existing checkout with another version: '+package['name'])
        subprocess.run(['git', '-C', str(path), 'diff', '--quiet', 'HEAD'], check=True)
    return {pkg['name']: pkg['rev'] for pkg in lock['packages']}


def main():
    lock = next((SUITE/'public').glob('*/*/lake-manifest.json'))
    root = Path('/opt/deps')
    pins = checkout_dependencies(lock, root)
    mathlib = root/'mathlib'
    packages = mathlib/'.lake/packages'
    packages.mkdir(parents=True, exist_ok=True)
    for name in sorted(pins.keys() - {'mathlib'}):
        link = packages/name
        if not link.exists():
            link.symlink_to(root/name, target_is_directory=True)
    subprocess.run(['/opt/lean/bin/lake', 'exe', 'cache', 'get'], cwd=mathlib, check=True)
    print(json.dumps({'status': 'fixed_dependency_cache_ready',
                      'pins': pins}))


if __name__ == '__main__':
    main()
