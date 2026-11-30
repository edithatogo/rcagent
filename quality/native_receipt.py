"""Advisory pytest node/phase receipts; no assertions or test text retained."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path

import pytest


@dataclass
class Receipt:
    observed: set[str]
    selected: set[str]
    outcomes: dict[str, tuple[tuple[str, str], ...]]
    exit_code: int


class Recorder:
    def __init__(self, destination: Path):
        self.destination = destination
        self.observed = []
        self.selected = []
        self.reports = []
        self.collection_errors = []

    def pytest_itemcollected(self, item):
        self.observed.append(item.nodeid)

    def pytest_collection_finish(self, session):
        self.selected = [item.nodeid for item in session.items]

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append(report.nodeid)

    def pytest_runtest_logreport(self, report):
        outcome = report.outcome
        if hasattr(report, 'wasxfail'):
            outcome = 'xfail' if report.skipped else 'xpass' if report.passed else 'failed'
        elif report.failed and isinstance(report.longrepr, str) and report.longrepr.startswith('[XPASS(strict)]'):
            outcome = 'strict_xpass'
        self.reports.append([report.nodeid, report.when, outcome])

    def pytest_sessionfinish(self, session, exitstatus):
        payload = {'exit': int(exitstatus), 'observed': self.observed, 'selected': self.selected,
                   'reports': self.reports, 'collection_errors': self.collection_errors}
        with self.destination.open('x', encoding='utf-8') as handle:
            json.dump(payload, handle, separators=(',', ':'))


def pytest_configure(config):
    destination = os.environ.get('RCAGENT_NATIVE_RECEIPT')
    if destination is None:
        raise pytest.UsageError('explicit native receipt destination required')
    config.pluginmanager.register(Recorder(Path(destination)), 'rcagent-native-recorder')


def identities(items):
    if not isinstance(items, list) or any(not isinstance(item, str) or not item for item in items) or len(items) != len(set(items)):
        raise ValueError('invalid or duplicate node identity')
    return set(items)


def read_receipt(path: Path, exit_code: int) -> Receipt:
    with path.open('rb') as handle:
        raw = handle.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError('oversized receipt')
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {'exit', 'observed', 'selected', 'reports', 'collection_errors'}:
        raise ValueError('invalid receipt shape')
    if type(data['exit']) is not int or data['exit'] != exit_code or exit_code not in {0, 1, 5} or data['collection_errors'] != []:
        raise ValueError('incomplete execution or collection failure')
    observed, selected = identities(data['observed']), identities(data['selected'])
    if not selected <= observed or bool(selected) == (exit_code == 5):
        raise ValueError('invalid selection')
    reports = data['reports']
    if not isinstance(reports, list):
        raise ValueError('invalid reports')
    outcomes = {node: [] for node in selected}
    for row in reports:
        if not isinstance(row, list) or len(row) != 3 or not all(isinstance(item, str) for item in row):
            raise ValueError('invalid report row')
        node, phase, outcome = row
        if node not in outcomes or phase not in {'setup', 'call', 'teardown'} or outcome not in {'passed', 'failed', 'skipped', 'xfail', 'xpass', 'strict_xpass'}:
            raise ValueError('unexpected report')
        outcomes[node].append((phase, outcome))
    for phases in outcomes.values():
        expected = ['setup', 'call', 'teardown'] if phases and phases[0] == ('setup', 'passed') else ['setup', 'teardown']
        if [phase for phase, _ in phases] != expected:
            raise ValueError('missing, duplicate or misordered execution phase')
    failures = any(outcome in {'failed', 'strict_xpass'} for phases in outcomes.values() for _, outcome in phases)
    if failures != (exit_code == 1):
        raise ValueError('exit and outcomes disagree')
    return Receipt(observed, selected, {node: tuple(phases) for node, phases in outcomes.items()}, exit_code)


def compare(baseline: Receipt, selected: Receipt, full: Receipt) -> dict[str, int]:
    if not baseline.selected or baseline.selected != baseline.observed or full.selected != full.observed:
        raise ValueError('independent full inventory missing')
    missing = full.selected - selected.selected
    return {
        'selected': len(selected.selected), 'full': len(full.selected),
        'collection_changes': len(baseline.selected ^ full.selected),
        'omitted_failures': sum(any(outcome in {'failed', 'strict_xpass'} for _, outcome in full.outcomes[node]) for node in missing),
        'omitted_changed_outcomes': sum(baseline.outcomes.get(node) != full.outcomes[node] for node in missing),
        'outcome_mismatches': sum(selected.outcomes[node] != full.outcomes[node] for node in selected.selected & full.selected),
        'unexpected_selected': len(selected.selected - full.selected),
        'unexpected_observed': len(selected.observed - full.selected),
    }
