"""Exercise fare normalization through Kiwi's HTTP adapter with synthetic responses."""

import asyncio
import json
from copy import deepcopy
from datetime import datetime, timedelta

import httpx
import pytest

from backend.app.fare_service import FareError, FareService
from backend.app.flight_fares import FlightSearch, IST
from backend.app.kiwi_fares import KiwiFareProvider


@pytest.fixture
def sample():
    day = datetime.now(IST).date() + timedelta(days=7)
    query = FlightSearch(origin='DEL', destination='BOM', departure_date=day, journey='one_way')

    def segment(origin, destination, departure, arrival, number):
        return {'from': origin, 'to': destination, 'fromCountry': 'India', 'toCountry': 'India',
                'carrier': 'AI', 'flightNumber': number, 'cabinClass': 'Economy',
                'departureTime': f'{day}T{departure}', 'arrivalTime': f'{day}T{arrival}'}

    first = segment('DEL', 'AMD', '08:00:00', '09:00:00', 'AI101')
    second = segment('AMD', 'BOM', '10:00:00', '11:00:00', 'AI102')
    leg = {'from': 'DEL', 'to': 'BOM', 'cabinClass': 'Economy', 'stops': 1,
           'route': ['DEL', 'AMD', 'BOM'], 'departureTime': first['departureTime'],
           'arrivalTime': second['arrivalTime'], 'segments': [first, second]}
    item = {'id': 'fixture-one', 'tripType': 'oneway', 'price': 8000, 'outbound': leg}
    document = {'currency': 'INR', 'passengers': {'adults': 1, 'children': 0, 'infants': 0},
                'itineraries': [item]}
    return query, document


@pytest.fixture
def nonstop_sample(sample):
    query, document = sample
    result = deepcopy(document)
    offer = result['itineraries'][0]
    offer.update(id='fixture-nonstop', price=6000)
    leg = offer['outbound']
    segment = leg['segments'][0]
    segment.update(to=leg['to'], arrivalTime=leg['arrivalTime'])
    leg.update(stops=0, segments=[segment], route=[leg['from'], leg['to']])
    return query, result


def rpc_transport(tool_response):
    async def respond(request):
        rpc = json.loads(request.content)
        if rpc['method'] == 'notifications/initialized':
            return httpx.Response(202)
        if rpc['method'] == 'initialize':
            return httpx.Response(200, json={
                'jsonrpc': '2.0', 'id': rpc['id'], 'result': {'protocolVersion': '2025-03-26'},
            })
        assert rpc['method'] == 'tools/call'
        return await tool_response(rpc)

    return httpx.MockTransport(respond)


def tool_reply(rpc, document):
    return {'jsonrpc': '2.0', 'id': rpc['id'], 'result': {'structuredContent': document, 'isError': False}}


def search(query, document):
    async def respond(rpc):
        return httpx.Response(200, json=tool_reply(rpc, document))

    async def run():
        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            return await KiwiFareProvider(client).search(query)

    return asyncio.run(run())


def assert_invalid(query, document):
    with pytest.raises(FareError) as failure:
        search(query, document)
    assert failure.value.code == 'invalid_response'


@pytest.mark.parametrize('probe', ['nonstop', 'empty', 'wrong_date', 'connecting', 'unavailable', 'slow'])
def test_connecting_sample_checks_for_nonstop_fares(sample, nonstop_sample, probe, monkeypatch):
    query, connecting = sample
    _, nonstop = nonstop_sample
    monkeypatch.setattr('backend.app.kiwi_fares.NONSTOP_PROBE_TIMEOUT_SECONDS', 0.05)
    calls = []

    async def respond(rpc):
        args = rpc['params']['arguments']
        calls.append(args)
        if args.get('max_sector_stopovers') != 0:
            return httpx.Response(200, json=tool_reply(rpc, connecting))
        if probe == 'unavailable':
            return httpx.Response(429)
        if probe == 'slow':
            await asyncio.Future()
        if probe == 'wrong_date':
            leg = nonstop['itineraries'][0]['outbound']
            day = query.departure_date + timedelta(days=1)
            leg.update(departureTime=f'{day}T08:00:00', arrivalTime=f'{day}T11:00:00')
            leg['segments'][0].update(departureTime=leg['departureTime'], arrivalTime=leg['arrivalTime'])
        result = {'empty': connecting | {'itineraries': []}, 'connecting': connecting}.get(probe, nonstop)
        return httpx.Response(200, json=tool_reply(rpc, result))

    async def run():
        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            service = FareService(provider=KiwiFareProvider(client), timeout_seconds=0.5, provider_cache_seconds=60)
            response = await service.estimate(query)
            assert await service.estimate(query) == response
            return response

    result = asyncio.run(run())
    assert result.estimation_method == 'market_reference'
    assert result.stop_profile == ([0] if probe == 'nonstop' else [1])
    assert result.estimated_median == (6000 if probe == 'nonstop' else 8000)
    assert ('sample includes connections' in result.disclaimer) == (probe != 'nonstop')
    assert len(calls) == 2
    assert calls[1] == calls[0] | {'max_sector_stopovers': 0}


@pytest.mark.parametrize(('category', 'value'), [('adults', True), ('infants', False), ('adults', 1.0)])
def test_passenger_echo_requires_integer_counts(sample, category, value):
    query, document = sample
    document['passengers'][category] = value
    assert_invalid(query, document)


@pytest.mark.parametrize(('field', 'value'), [('currency', 'USD'), ('priceBasis', 'per_passenger'),
                                               ('priceScope', 'per_leg')])
def test_per_offer_monetary_fields_cannot_contradict_request(sample, field, value):
    query, document = sample
    document['itineraries'][0][field] = value
    assert_invalid(query, document)


def test_identical_duplicate_is_one_observation(sample):
    query, document = sample
    document['itineraries'].append(deepcopy(document['itineraries'][0]))
    quotes = search(query, document)
    assert [(quote.id, quote.fare.amount) for quote in quotes] == [('fixture-one', 8000)]


def test_duplicate_id_with_conflicting_prices_is_rejected(sample):
    query, document = sample
    document['itineraries'].append({**document['itineraries'][0], 'price': 6000})
    assert_invalid(query, document)


@pytest.mark.parametrize(('segment', 'field', 'clock'), [
    (1, 'departureTime', '08:50:00'),  # Departs before the connection arrives.
    (0, 'arrivalTime', '07:55:00'),  # Arrives before this segment departs.
])
def test_connection_times_are_chronologically_consistent(sample, segment, field, clock):
    query, document = sample
    document['itineraries'][0]['outbound']['segments'][segment][field] = f'{query.departure_date}T{clock}'
    assert_invalid(query, document)


@pytest.mark.parametrize('value', [True, '1', 1.0, 0.5, -1])
def test_stop_count_is_a_nonnegative_json_integer(sample, value):
    query, document = sample
    document['itineraries'][0]['outbound']['stops'] = value
    assert_invalid(query, document)


@pytest.mark.parametrize('batched', [False, True])
def test_complete_streamed_reply_can_be_used_before_the_stream_closes(sample, batched):
    query, document = sample

    class ReplyStream(httpx.AsyncByteStream):
        def __init__(self, reply):
            self.reply = json.dumps(reply).encode('utf-8')

        async def __aiter__(self):
            yield b': keepalive\r\n\r\ndata: {"jsonrpc":"2.0","method":"notifications/progress"}\r\n\r\n'
            yield b'data: ' + self.reply[:20]
            yield self.reply[20:] + b'\r\n\r'
            yield b'\n'
            await asyncio.Future()

    async def respond(rpc):
        reply = tool_reply(rpc, document)
        if batched:
            reply = [{'jsonrpc': '2.0', 'method': 'notifications/progress'}, reply]
        return httpx.Response(200, headers={'Content-Type': 'text/event-stream'},
                              stream=ReplyStream(reply))

    async def run():
        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            service = FareService(provider=KiwiFareProvider(client), timeout_seconds=0.2)
            return await service.estimate(query)

    assert asyncio.run(run()).estimation_method == 'market_reference'


@pytest.mark.parametrize('change', ['wrong_version', 'wrong_id_type', 'result_with_error'])
def test_malformed_jsonrpc_reply_cannot_produce_a_quote(sample, change):
    query, document = sample

    async def respond(rpc):
        reply = tool_reply(rpc, document)
        if change == 'wrong_version':
            reply['jsonrpc'] = '1.0'
        elif change == 'wrong_id_type':
            reply['id'] = float(rpc['id'])
        else:
            reply['error'] = {'code': -32603, 'message': 'Internal error'}
        return httpx.Response(200, json=reply)

    async def run():
        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            return await KiwiFareProvider(client).search(query)

    with pytest.raises(FareError) as failure:
        asyncio.run(run())
    assert failure.value.code == 'invalid_response'


@pytest.mark.parametrize('fail_first_lookup', [False, True])
def test_concurrent_identical_searches_share_upstream_result(nonstop_sample, fail_first_lookup):
    query, document = nonstop_sample

    async def run():
        started, release = asyncio.Event(), asyncio.Event()
        calls = []

        async def respond(rpc):
            calls.append(rpc['params']['arguments'])
            first_call = len(calls) == 1
            started.set()
            await release.wait()
            if first_call and fail_first_lookup:
                return httpx.Response(429)
            return httpx.Response(200, json=tool_reply(rpc, document))

        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            service = FareService(provider=KiwiFareProvider(client), provider_cache_seconds=60)
            pending = [asyncio.create_task(service.estimate(query)) for _ in range(5)]
            await started.wait()
            await asyncio.sleep(0)
            release.set()
            results = await asyncio.gather(*pending, return_exceptions=True)
            assert len(calls) == 1
            if fail_first_lookup:
                assert all(isinstance(result, FareError) and result.code == 'rate_limit' for result in results)
            else:
                assert all(result.estimation_method == 'market_reference' for result in results)
            assert (await service.estimate(query)).estimation_method == 'market_reference'
            assert len(calls) == (2 if fail_first_lookup else 1)

    asyncio.run(run())


def test_cancelling_one_waiter_preserves_another_identical_search(nonstop_sample):
    query, document = nonstop_sample

    async def run():
        started, release = asyncio.Event(), asyncio.Event()
        calls = 0

        async def respond(rpc):
            nonlocal calls
            calls += 1
            started.set()
            await release.wait()
            return httpx.Response(200, json=tool_reply(rpc, document))

        async with httpx.AsyncClient(transport=rpc_transport(respond)) as client:
            service = FareService(provider=KiwiFareProvider(client))
            first = asyncio.create_task(service.estimate(query))
            await started.wait()
            second = asyncio.create_task(service.estimate(query))
            await asyncio.sleep(0)
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            release.set()
            assert (await second).estimation_method == 'market_reference'
            assert calls == 1

    asyncio.run(run())


@pytest.mark.parametrize('connection_airport', ['', 'AMD-bus', 'DEL'])
def test_malformed_intermediate_airport_cannot_produce_a_quote(sample, connection_airport):
    query, document = sample
    leg = document['itineraries'][0]['outbound']
    leg['route'][1] = connection_airport
    leg['segments'][0]['to'] = connection_airport
    leg['segments'][1]['from'] = connection_airport
    assert_invalid(query, document)
