"""Install or verify the two frozen binaries from an authorized local artifact copy."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODELS = ('cabin_2023', 'network_2020')


def restore_models(root: Path, source: Path | None = None) -> None:
    pending = []
    for model in MODELS:
        relative = Path('models') / model / 'model.cbm'
        destination = root / relative
        metadata = json.loads(destination.with_name('metadata.json').read_text(encoding='utf-8'))
        expected = metadata['artifact_sha256']
        if destination.exists() or source is None:
            candidate = destination
        else:
            candidate = source / relative
        if not candidate.is_file():
            raise ValueError(f'{model}: supply the original model.cbm from the authorized artifact archive.')
        contents = candidate.read_bytes()
        if sha256(contents).hexdigest() != expected:
            raise ValueError(f'{model}: model SHA-256 does not match the source metadata.')
        if candidate != destination:
            pending.append((destination, contents))

    # Verify both models before changing any file. Exclusive creation keeps
    # existing artifacts intact, including artifacts created by another process.
    for destination, contents in pending:
        with destination.open('xb') as target:
            target.write(contents)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-directory', type=Path, help='Local archive root containing models/<cohort>/model.cbm')
    args = parser.parse_args()
    try:
        restore_models(ROOT, args.from_directory)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'{error}\n')
    print('SHA-256 verified for both frozen CatBoost models.')


if __name__ == '__main__':
    main()
