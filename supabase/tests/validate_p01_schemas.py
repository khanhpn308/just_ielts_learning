"""Validate versioned contracts against synthetic examples with local reference resolution."""
import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

root = Path(__file__).resolve().parents[2] / 'docs/learner-state/p01'
schemas = {
    path.name.removesuffix('.schema.json'): json.loads(path.read_text())
    for path in (root / 'schemas/v1').glob('*.schema.json')
}
registry = Registry().with_resources(
    (schema['$id'], Resource.from_contents(schema)) for schema in schemas.values()
)
for schema in schemas.values():
    Draft202012Validator.check_schema(schema)

fixture = json.loads((root / 'fixtures/event-examples.json').read_text())
submit = Draft202012Validator(schemas['submit'], registry=registry, format_checker=FormatChecker())
submissions = fixture['submissions']
types = {event['event_type'] for batch in submissions for event in batch['events']}
assert types == set(schemas['payloads']['$defs']), types
for batch in submissions:
    submit.validate(batch)
    for event in batch['events']:
        candidate = copy.deepcopy(event)
        candidate['payload']['unknown_field'] = True
        assert not submit.is_valid({'batch_id': batch['batch_id'], 'events': [candidate]}), event['event_type']

for case in fixture['invalid']:
    assert not submit.is_valid(case['submission']), case['name']
for name in ('receipt', 'committed-event'):
    Draft202012Validator(schemas[name], registry=registry, format_checker=FormatChecker()).validate(fixture[name])
print(f'JSON Schema: {len(types)} event types, {len(types) + len(fixture["invalid"])} negative cases, receipt and committed envelope passed')
