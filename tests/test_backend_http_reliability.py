"""HTTP and artifact failure regressions without external fare lookups."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.flight_fares import IST
from backend.app.services import ModelStore
from skylens.features import FEATURES

pytestmark = pytest.mark.local_data
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('SKYLENS_KIWI_FARES_ENABLED', 'false')
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield client


@pytest.mark.parametrize('date_kind', ['datetime', 'timestamp', 'numeric_string'])
@pytest.mark.parametrize('date_field', ['departure_date', 'return_date'])
def test_flight_dates_reject_datetime_and_epoch_values(client, date_field, date_kind):
    day = datetime.now(IST).date() + timedelta(days=2)
    midnight = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    values = {'datetime': midnight.isoformat(), 'timestamp': int(midnight.timestamp()),
              'numeric_string': str(int(midnight.timestamp()))}
    good_body = {'origin': 'DEL', 'destination': 'BOM', 'journey': 'round_trip',
                 'departure_date': day.isoformat(), 'return_date': day.isoformat()}
    assert client.post('/flights/estimate', json=good_body).json()['detail']['code'] == 'unconfigured'
    response = client.post('/flights/estimate', json=good_body | {date_field: values[date_kind]})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', date_field]


@pytest.mark.parametrize('path', ['/supported-options', '/airports', '/airports?supported_only=false',
                                  '/airlines', '/fare-semantics', '/route-coverage', '/feature-importance'])
def test_unknown_research_model_is_a_query_validation_error(client, path):
    separator = '&' if '?' in path else '?'
    response = client.get(f'{path}{separator}model_id=unknown')
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['query', 'model_id']


@pytest.mark.parametrize(('endpoint', 'artifact'), [('/coverage', 'data/metadata/coverage_counts.json'),
    ('/fare-semantics', 'data/metadata/phase2/fare_semantics.json')])
@pytest.mark.parametrize('contents', [None, 'malformed', '[]', '{}'])
def test_missing_or_malformed_research_metadata_returns_503(client, monkeypatch, tmp_path, endpoint, artifact, contents):
    monkeypatch.setattr(main, 'ROOT', tmp_path)
    if contents is not None:
        path = tmp_path / artifact
        path.parent.mkdir(parents=True)
        path.write_text(contents, encoding='utf-8')

    response = client.get(endpoint)
    assert response.status_code == 503
    assert 'unavailable' in response.json()['detail']


def test_corrupt_research_airport_columns_do_not_mark_directory_ready(tmp_path):
    airport_report = tmp_path / 'reports/airport_fare_coverage.csv'
    airport_report.parent.mkdir(parents=True)
    airport_report.write_text('unexpected_column\nexample\n', encoding='utf-8')

    assert ModelStore(tmp_path).airports.empty


def test_corrupt_support_columns_keep_the_model_unavailable(tmp_path):
    model_folder = tmp_path / 'models/cabin_2023'
    model_folder.mkdir(parents=True)
    for name in ['model.cbm', 'metadata.json', 'feature_importance.csv']:
        shutil.copyfile(ROOT / 'models/cabin_2023' / name, model_folder / name)
    (tmp_path / 'reports').mkdir()
    shutil.copyfile(ROOT / 'reports/cabin_2023_subgroup_metrics.csv',
                    tmp_path / 'reports/cabin_2023_subgroup_metrics.csv')
    (model_folder / 'support.csv').write_text('eligible,unexpected_column\nTrue,example\n', encoding='utf-8')

    model_store = ModelStore(tmp_path)
    assert 'cabin_2023' not in model_store.models
    assert 'cabin_2023' in model_store.errors


@pytest.mark.parametrize('field', ['features', 'categorical_features', 'native_indices'])
def test_model_loader_rejects_conflicting_feature_schema(tmp_path, monkeypatch, field):
    folder = tmp_path / 'models/cabin_2023'
    shutil.copytree(ROOT / 'models/cabin_2023', folder)
    (tmp_path / 'reports').mkdir()
    shutil.copyfile(ROOT / 'reports/cabin_2023_subgroup_metrics.csv',
                    tmp_path / 'reports/cabin_2023_subgroup_metrics.csv')
    if field == 'native_indices':
        model_type = type(ModelStore(ROOT).get('cabin_2023')['model'])
        with monkeypatch.context() as patcher:
            patcher.setattr(model_type, 'get_cat_feature_indices', lambda self: [0, 1, 2, 4])
            store = ModelStore(tmp_path)
    else:
        metadata_path = folder / 'metadata.json'
        metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        metadata[field].reverse()
        metadata_path.write_text(json.dumps(metadata), encoding='utf-8')
        store = ModelStore(tmp_path)
    assert 'cabin_2023' in store.errors
    assert 'cabin_2023' not in store.models


def test_invalid_native_shap_is_reported_as_unavailable(client, monkeypatch):
    profile = client.get('/supported-options').json()['combinations'][0]
    payload = {key: profile[key] for key in ('origin', 'destination', 'airline', 'cabin_class', 'stops')}
    payload.update(model_id='cabin_2023', days_left=profile['lead_min'], duration_minutes=profile['duration_min'],
                   departure_hour=profile['hour_min'], research_acknowledged=True)
    model = main.app.state.store.get('cabin_2023')['model']
    monkeypatch.setattr(model, 'get_feature_importance', lambda *args, **kwargs: np.full((1, len(FEATURES) + 1), np.nan))

    response = client.post('/research/explain', json=payload)
    assert response.status_code == 503
    assert 'valid research explanation' in response.json()['detail']


def test_unexpected_errors_keep_allowed_cors_and_omit_exception_text(client, monkeypatch, caplog):
    private_detail = 'private-error-sentinel'

    def fail(_):
        raise RuntimeError(private_detail)

    monkeypatch.setattr(main.app.state.store, 'options', fail)
    allowed = 'http://localhost:5173'
    response = client.get('/supported-options', headers={'Origin': allowed})
    assert response.status_code == 500
    assert response.headers.get('Access-Control-Allow-Origin') == allowed
    assert private_detail not in response.text + caplog.text
    assert any('/supported-options' in record.message and 'RuntimeError' in record.message
               for record in caplog.records)

    response = client.get('/supported-options', headers={'Origin': 'https://unlisted.invalid'})
    assert response.status_code == 500
    assert 'Access-Control-Allow-Origin' not in response.headers


def test_unexpected_exception_escaping_to_the_server_is_sanitized(client, monkeypatch):
    private_detail = 'private-error-sentinel'

    def fail(_):
        raise RuntimeError(private_detail)

    monkeypatch.setattr(main.app.state.store, 'options', fail)
    strict_client = TestClient(main.app)
    with pytest.raises(RuntimeError) as caught:
        strict_client.get('/supported-options')
    assert private_detail not in str(caught.value)
    assert caught.value.__suppress_context__
