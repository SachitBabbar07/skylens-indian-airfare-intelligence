"""Read-only fallback through Kiwi.com's public flight-search MCP endpoint."""

import asyncio
import json
import logging
import os
import re
import ssl
import sys
from datetime import datetime, timezone
from decimal import Decimal
from itertools import count

import httpx

from backend.app.fare_service import DEFAULT_FARE_TIMEOUT_SECONDS, FareError
from backend.app.flight_fares import DOMESTIC_AIRLINES, IST, Fare, FlightLeg, FlightSearch, LiveQuote, SearchSupport


KIWI_URL = 'https://mcp.kiwi.com'
MAX_RESPONSE_BYTES = 2_000_000
NONSTOP_PROBE_TIMEOUT_SECONDS = 4
EVENT_LINE_END = re.compile(rb'[\r\n]')
LOG = logging.getLogger(__name__)
AIRLINE_CODES = {
    'air_india': 'AI', 'air_india_express': 'IX', 'akasa_air': 'QP', 'alliance_air': '9I', 'fly91': 'IC',
    'indiaone_air': 'I7', 'indigo': '6E', 'spicejet': 'SG', 'star_air': 'S5',
}
AIRLINE_NAMES = {code: DOMESTIC_AIRLINES[key] for key, code in AIRLINE_CODES.items()}
CABINS = {
    'economy': ('M', {'economy'}), 'premium_economy': ('W', {'premium economy'}),
    'business': ('C', {'business', 'business class'}), 'first': ('F', {'first', 'first class'}),
}


class KiwiFareProvider:
    support = SearchSupport(journeys=['one_way', 'round_trip'],
                            cabins=['economy', 'premium_economy', 'business', 'first'],
                            children=True, infants=True, airlines=list(AIRLINE_CODES))

    def __init__(self, client: httpx.AsyncClient | None = None):
        if client is None:
            verify = (ssl.create_default_context() if sys.platform == 'win32'
                      and not (os.getenv('SSL_CERT_FILE') or os.getenv('SSL_CERT_DIR')) else True)
            client = httpx.AsyncClient(verify=verify, timeout=10, follow_redirects=False,
                                       limits=httpx.Limits(keepalive_expiry=60))
        self.client = client
        self._init_lock = asyncio.Lock()
        self._initialized = False
        self._ids = count(1)
        self._headers = {'Accept': 'application/json, text/event-stream'}

    def supports_route(self, request: FlightSearch) -> bool:
        # The calling endpoint validates the IATA codes against the Indian airport directory.
        return request.travellers.infants <= 4

    async def close(self) -> None:
        await self.client.aclose()

    async def _initialize(self) -> None:
        async with self._init_lock:
            if self._initialized:
                return
            self._headers = {'Accept': 'application/json, text/event-stream'}
            init = await self._rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {},
                                                'clientInfo': {'name': 'SkyLens', 'version': '0.1.0'}})
            version = init.get('protocolVersion')
            if not isinstance(version, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', version):
                raise FareError('invalid_response')
            self._headers['MCP-Protocol-Version'] = version
            await self._rpc('notifications/initialized', notification=True)
            self._initialized = True

    async def _rpc(self, method: str, params: dict | None = None, *, notification: bool = False) -> dict:
        request_id = next(self._ids)
        message = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            message['params'] = params
        if not notification:
            message['id'] = request_id
        try:
            async with self.client.stream('POST', KIWI_URL, headers=self._headers, json=message) as response:
                if response.status_code == 404 and method != 'initialize':
                    self._initialized = False
                if not response.is_success:
                    codes = {401: 'authentication', 402: 'quota', 429: 'rate_limit'}
                    LOG.warning('Kiwi fare service rejected operation=%s HTTP=%d', method, response.status_code)
                    raise FareError(codes.get(response.status_code, 'unavailable'))
                if method == 'initialize' and (session := response.headers.get('Mcp-Session-Id')):
                    self._headers['Mcp-Session-Id'] = session
                if notification and response.status_code == 202:
                    return {}
                envelope = await _read_reply(response, request_id)
        except httpx.TimeoutException:
            LOG.warning('Kiwi fare service timed out operation=%s', method)
            raise FareError('timeout') from None
        except httpx.HTTPError as error:
            if 'CERTIFICATE_VERIFY_FAILED' in str(error):
                LOG.warning('Kiwi fare transport failed operation=%s category=tls_verification', method)
                raise FareError('tls_verification') from None
            LOG.warning('Kiwi fare transport failed operation=%s category=%s', method, type(error).__name__)
            raise FareError('unavailable') from None
        except (ValueError, TypeError):
            raise FareError('invalid_response') from None
        if 'error' in envelope:
            raise FareError('unavailable')
        result = envelope.get('result')
        if not isinstance(result, dict):
            raise FareError('invalid_response')
        return result

    async def search(self, request: FlightSearch) -> list[LiveQuote]:
        loop = asyncio.get_running_loop()
        started = loop.time()
        await self._initialize()
        carrier = AIRLINE_CODES.get(request.airline)
        cabin_code, cabin_labels = CABINS[request.cabin]
        args = {'flyFrom': request.origin, 'flyTo': request.destination,
                'departureDate': request.departure_date.strftime('%d/%m/%Y'), 'departureDateFlexDays': 0,
                **request.travellers.model_dump(), 'cabinClass': cabin_code, 'currency': 'INR', 'locale': 'en',
                'allow_self_transfer': False, 'allow_diff_airport_connection': False}
        if carrier:
            args['select_airlines'] = carrier
        if request.return_date:
            args.update(returnDate=request.return_date.strftime('%d/%m/%Y'), returnDateFlexDays=0)
        quotes = await self._search_offers(request, args, carrier, cabin_labels)
        if not quotes or any(_is_upcoming_nonstop(quote) for quote in quotes):
            return quotes

        # The provider caps the default price-sorted list. Ask explicitly for
        # nonstop availability before using connecting fares from that list.
        remaining = DEFAULT_FARE_TIMEOUT_SECONDS - (loop.time() - started) - 0.5
        if remaining <= 0:
            return quotes
        try:
            async with asyncio.timeout(min(NONSTOP_PROBE_TIMEOUT_SECONDS, remaining)):
                nonstop = await self._search_offers(request, args | {'max_sector_stopovers': 0}, carrier, cabin_labels)
        except (FareError, TimeoutError):
            return quotes
        return [quote for quote in nonstop if _is_upcoming_nonstop(quote)] or quotes

    async def _search_offers(self, request: FlightSearch, args: dict, carrier: str | None,
                             cabin_labels: set[str]) -> list[LiveQuote]:
        result = await self._rpc('tools/call', {'name': 'search-flight', 'arguments': args})
        data = result.get('structuredContent')
        if result.get('isError') or not isinstance(data, dict):
            raise FareError('invalid_response')
        if data.get('error'):
            raise FareError('unavailable')
        party = data.get('passengers')
        if (data.get('currency') != 'INR' or party != request.travellers.model_dump()
                or any(type(count) is not int for count in party.values())
                or not isinstance(data.get('itineraries'), list)):
            raise FareError('invalid_response')
        retrieved = datetime.now(timezone.utc)
        quotes = {}
        for entry in data['itineraries']:
            try:
                quote = _quote(entry, request, retrieved, carrier, cabin_labels)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if quote.id in quotes and quotes[quote.id] != quote:
                raise FareError('invalid_response')
            quotes[quote.id] = quote
        if data['itineraries'] and not quotes:
            raise FareError('invalid_response')
        return list(quotes.values())


def _is_upcoming_nonstop(quote: LiveQuote) -> bool:
    return quote.legs[0].departure > quote.retrieved_at and all(leg.stops == 0 for leg in quote.legs)


async def _read_reply(response: httpx.Response, request_id: int) -> dict:
    content_type = response.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
    is_event_stream = content_type == 'text/event-stream'
    body = bytearray()
    data_lines = []
    line_start = 0
    async for chunk in response.aiter_bytes():
        offset = len(body)
        if offset + len(chunk) > MAX_RESPONSE_BYTES:
            raise FareError('invalid_response')
        body.extend(chunk)
        if not is_event_stream:
            continue
        for ending in EVENT_LINE_END.finditer(chunk):
            line_end = offset + ending.start()
            # Consume CRLF as one delimiter, including when split across chunks.
            if line_end and body[line_end - 1:line_end + 1] == b'\r\n':
                line_start = line_end + 1
                continue
            line = body[line_start:line_end]
            line_start = line_end + 1
            if line.startswith(b'data:'):
                data_lines.append(line[5:].removeprefix(b' '))
            elif not line and data_lines:
                if (message := _matching_reply(b'\n'.join(data_lines), request_id)) is not None:
                    # A full response identifies the end of this RPC even if the stream stays open.
                    return message
                data_lines.clear()
    if not is_event_stream:
        if (message := _matching_reply(body, request_id)) is not None:
            return message
    raise FareError('invalid_response')


def _matching_reply(payload: bytes | bytearray, request_id: int) -> dict | None:
    decoded = json.loads(payload, parse_float=Decimal)
    messages = decoded if isinstance(decoded, list) else [decoded]
    for message in messages:
        if not isinstance(message, dict) or message.get('id') != request_id or 'method' in message:
            continue
        if (message.get('jsonrpc') != '2.0' or type(message['id']) is not int
                or ('result' in message) == ('error' in message)):
            raise FareError('invalid_response')
        return message
    return None


def _quote(entry: dict, request: FlightSearch, retrieved: datetime, carrier: str | None,
           cabins: set[str]) -> LiveQuote:
    is_return = request.journey == 'round_trip'
    if entry['tripType'] != ('return' if is_return else 'oneway') or bool(entry.get('inbound')) != is_return:
        raise ValueError('Trip type mismatch')
    legs = [_leg(entry['outbound'], carrier, cabins)]
    if is_return:
        legs.append(_leg(entry['inbound'], carrier, cabins))
    actual = [(leg.origin, leg.destination, leg.departure.astimezone(IST).date()) for leg in legs]
    expected = [(request.origin, request.destination, request.departure_date)]
    if is_return:
        expected.append((request.destination, request.origin, request.return_date))
    if actual != expected or (is_return and legs[1].departure < legs[0].arrival):
        raise ValueError('Requested itinerary mismatch')
    price = entry['price']
    if (type(price) not in (int, Decimal) or entry.get('currency', 'INR') != 'INR'
            or any(entry.get(field, 'party_total') != 'party_total' for field in ('priceBasis', 'priceScope'))):
        raise ValueError('Expected structured numerical price')
    return LiveQuote(id=entry['id'], source='live_quote', source_name='Kiwi.com', availability='available',
                     retrieved_at=retrieved, journey=request.journey, cabin=request.cabin, travellers=request.travellers,
                     legs=legs, fare=Fare(amount=price, currency='INR', basis='party_total', taxes='unknown', fees='unknown'))


def _local_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=IST)


def _leg(value: dict, carrier: str | None, cabins: set[str]) -> FlightLeg:
    segments = value['segments']
    if (not isinstance(segments, list) or not segments or value['cabinClass'].casefold() not in cabins
            or type(value['stops']) is not int or value['stops'] != len(segments) - 1):
        raise ValueError('Incomplete itinerary')
    airlines = []
    flight_numbers = []
    previous_airport = value['from']
    start = _local_time(value['departureTime'])
    end = _local_time(value['arrivalTime'])
    previous_arrival = start
    for segment in segments:
        code = segment['carrier']
        flight = segment['flightNumber'].replace(' ', '')
        destination = segment['to']
        departure = _local_time(segment['departureTime'])
        arrival = _local_time(segment['arrivalTime'])
        if (segment['from'] != previous_airport or segment['fromCountry'] != 'India' or segment['toCountry'] != 'India'
                or destination == previous_airport or not re.fullmatch(r'[A-Z]{3}', destination)
                or departure < previous_arrival or arrival <= departure
                or segment['cabinClass'].casefold() not in cabins or (carrier is not None and code != carrier)
                or not re.fullmatch(r'[A-Z0-9]{2}', code) or not re.fullmatch(r'[A-Z0-9]{2,12}', flight)):
            raise ValueError('Unsupported segment')
        airlines.append(AIRLINE_NAMES.get(code, segment.get('carrierName') or code))
        flight_numbers.append(flight)
        previous_airport = destination
        previous_arrival = arrival
    if (previous_airport != value['to'] or _local_time(segments[0]['departureTime']) != start
            or _local_time(segments[-1]['arrivalTime']) != end):
        raise ValueError('Segment endpoints disagree')
    return FlightLeg(origin=value['from'], destination=value['to'], departure=start, arrival=end,
                     airlines=list(dict.fromkeys(airlines)), flight_numbers=flight_numbers, stops=value['stops'],
                     duration_minutes=round((end - start).total_seconds() / 60))
