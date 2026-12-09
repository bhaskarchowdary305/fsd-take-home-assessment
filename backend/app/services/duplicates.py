"""Detect records within one source that describe the same meeting."""

from itertools import combinations

from app.config import Settings
from app.services.models import EventGroup, NormalizedEvent, Severity
from app.utils.text import normalize_text
from app.utils.timeparse import minutes_between


def _same_client(left: NormalizedEvent, right: NormalizedEvent,
                 settings: Settings) -> bool:
    if left.external_handles & right.external_handles:
        return True
    left_client = normalize_text(left.client_name)
    right_client = normalize_text(right.client_name)
    return bool(left_client) and left_client == right_client and (
        left_client not in settings.placeholder_client_names
    )


def is_duplicate(left: NormalizedEvent, right: NormalizedEvent,
                 settings: Settings) -> bool:
    """Decide whether two same-source records are the same meeting."""
    if left.start is None or right.start is None:
        return False
    if left.meeting_date != right.meeting_date:
        return False
    if minutes_between(left.start, right.start) > (
            settings.duplicate_window_minutes):
        return False
    return _same_client(left, right, settings)


def _find(parent: dict[str, str], key: str) -> str:
    while parent[key] != key:
        parent[key] = parent[parent[key]]
        key = parent[key]
    return key


def group_duplicates(events: list[NormalizedEvent],
                     settings: Settings) -> list[EventGroup]:
    """Cluster duplicate records; every event lands in exactly one group."""
    parent = {event.key: event.key for event in events}
    for left, right in combinations(events, 2):
        if is_duplicate(left, right, settings):
            parent[_find(parent, left.key)] = _find(parent, right.key)

    clusters: dict[str, list[NormalizedEvent]] = {}
    for event in events:
        clusters.setdefault(_find(parent, event.key), []).append(event)

    groups = []
    for members in clusters.values():
        members.sort(key=lambda item: item.record_id)
        group = EventGroup(primary=members[0], duplicates=members[1:])
        if group.duplicates:
            ids = ", ".join(member.record_id for member in members)
            for member in members:
                member.add_issue(
                    "record", Severity.WARNING,
                    f"Possible duplicate within {member.source} source: "
                    f"{ids}.",
                )
        groups.append(group)
    return groups
