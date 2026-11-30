"""Local artifact restoration failures never replace a model."""

from hashlib import sha256
import json

import pytest

from scripts.restore_runtime_models import restore_models


def model_files(root, archive):
    for model in ('cabin_2023', 'network_2020'):
        data = f'{model} test-only binary'.encode()
        path = root / 'models' / model
        path.mkdir(parents=True)
        (path / 'metadata.json').write_text(json.dumps({'artifact_sha256': sha256(data).hexdigest()}))
        copy = archive / 'models' / model
        copy.mkdir(parents=True)
        (copy / 'model.cbm').write_bytes(data)


def test_restore_copies_only_verified_runtime_models(tmp_path):
    root, archive = tmp_path / 'app', tmp_path / 'archive'
    model_files(root, archive)
    restore_models(root, archive)
    restore_models(root)
    for binary in archive.glob('models/*/model.cbm'):
        assert (root / binary.relative_to(archive)).read_bytes() == binary.read_bytes()


def test_restore_checks_all_inputs_before_writing(tmp_path):
    root, archive = tmp_path / 'app', tmp_path / 'archive'
    model_files(root, archive)
    (archive / 'models/network_2020/model.cbm').write_bytes(b'invalid binary')
    with pytest.raises(ValueError, match='network_2020'):
        restore_models(root, archive)
    assert not list(root.glob('models/*/model.cbm'))


def test_restore_preserves_an_existing_mismatched_file(tmp_path):
    root, archive = tmp_path / 'app', tmp_path / 'archive'
    model_files(root, archive)
    existing = root / 'models/cabin_2023/model.cbm'
    existing.write_bytes(b'local file')
    with pytest.raises(ValueError, match='cabin_2023'):
        restore_models(root, archive)
    assert existing.read_bytes() == b'local file'
