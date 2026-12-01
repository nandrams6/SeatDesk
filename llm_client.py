import os
from mock_llm import mock_parse_trip_request
from schemas import TripQuery

def extract_trip_query(text):
    if os.getenv('LLM_MODE','mock') != 'mock':
        raise ValueError('Only mock mode is configured')
    return TripQuery.model_validate_json(mock_parse_trip_request(text))
