"""Score and pair CRM records with calendar records."""

from app.config import Settings
from app.services.models import EventGroup, MatchResult, NormalizedEvent
from app.utils.text import (
    containment,
    email_local_part,
    jaccard,
    normalize_text,
    person_handle,
    tokenize,
)
from app.utils.timeparse import minutes_between

MIN_COMPANY_TOKEN_LENGTH = 4


def _time_score(crm: NormalizedEvent, cal: NormalizedEvent,
                settings: Settings) -> float | None:
    if crm.start is None or cal.start is None:
        return None
    diff = minutes_between(crm.start, cal.start)
    return max(0.0, 1 - diff / settings.match_time_window_minutes)


def _company_matches(crm: NormalizedEvent, cal: NormalizedEvent) -> bool:
    company_tokens = {
        token for token in tokenize(crm.client_company)
        if len(token) >= MIN_COMPANY_TOKEN_LENGTH
    }
    if company_tokens & tokenize(cal.title):
        return True
    return any(
        token in domain
        for token in company_tokens
        for domain in cal.external_domains
    )


def _client_score(crm: NormalizedEvent, cal: NormalizedEvent,
                  settings: Settings) -> float | None:
    has_client = bool(crm.client_name or crm.client_company)
    if not has_client:
        return None if not cal.external_handles else 0.0

    client = normalize_text(crm.client_name)
    if client and client not in settings.placeholder_client_names:
        handle = person_handle(crm.client_name)
        if handle and handle in cal.external_handles:
            return 1.0
    if _company_matches(crm, cal):
        return settings.company_match_score
    return 0.0


def _title_score(crm: NormalizedEvent, cal: NormalizedEvent) -> float | None:
    crm_tokens = tokenize(f"{crm.title or ''} {crm.client_company or ''}")
    cal_tokens = tokenize(cal.title)
    if not crm_tokens or not cal_tokens:
        return None
    return jaccard(crm_tokens, cal_tokens)


def _owner_score(crm: NormalizedEvent,
                 cal: NormalizedEvent) -> float | None:
    if not crm.owner_handle:
        return None
    handles = {email_local_part(email) for email in cal.attendees}
    if cal.owner_handle:
        handles.add(cal.owner_handle)
    return 1.0 if crm.owner_handle in handles else 0.0


def _location_score(crm: NormalizedEvent,
                    cal: NormalizedEvent) -> float | None:
    if not crm.location or not cal.location:
        return None
    return containment(tokenize(crm.location), tokenize(cal.location))


def score_pair(crm: NormalizedEvent, cal: NormalizedEvent,
               settings: Settings) -> tuple[float, dict[str, float]]:
    """Return a weighted similarity score in [0, 1] and its components."""
    if crm.meeting_date is None or crm.meeting_date != cal.meeting_date:
        return 0.0, {}

    components = {
        "time": (_time_score(crm, cal, settings), settings.weight_time),
        "client": (_client_score(crm, cal, settings), settings.weight_client),
        "title": (_title_score(crm, cal), settings.weight_title),
        "owner": (_owner_score(crm, cal), settings.weight_owner),
        "location": (_location_score(crm, cal), settings.weight_location),
    }
    available = {
        name: (score, weight)
        for name, (score, weight) in components.items()
        if score is not None
    }
    if "time" not in available and "client" not in available:
        return 0.0, {}

    total_weight = sum(weight for _, weight in available.values())
    if total_weight <= 0:
        return 0.0, {}
    score = sum(score * weight for score, weight in available.values())
    breakdown = {
        name: round(score, 3) for name, (score, _) in available.items()
    }
    return score / total_weight, breakdown


def _best_member(crm: NormalizedEvent, group: EventGroup,
                 settings: Settings
                 ) -> tuple[NormalizedEvent, float, dict[str, float]]:
    scored = [
        (member, *score_pair(crm, member, settings))
        for member in group.members
    ]
    return max(scored, key=lambda item: item[1])


def match_groups(crm_groups: list[EventGroup],
                 calendar_groups: list[EventGroup],
                 settings: Settings) -> list[MatchResult]:
    """Pair CRM and calendar groups one-to-one, highest score first."""
    candidates = []
    for crm_group in crm_groups:
        for cal_group in calendar_groups:
            member, score, breakdown = _best_member(
                crm_group.primary, cal_group, settings
            )
            if score >= settings.match_threshold:
                candidates.append((score, crm_group, cal_group, member,
                                   breakdown))

    candidates.sort(key=lambda item: item[0], reverse=True)
    used_crm: set[int] = set()
    used_cal: set[int] = set()
    matches = []
    for score, crm_group, cal_group, member, breakdown in candidates:
        if id(crm_group) in used_crm or id(cal_group) in used_cal:
            continue
        if member is not cal_group.primary:
            others = [m for m in cal_group.members if m is not member]
            cal_group.primary, cal_group.duplicates = member, others
        used_crm.add(id(crm_group))
        used_cal.add(id(cal_group))
        matches.append(MatchResult(crm_group, cal_group, round(score, 3),
                                   breakdown))
    return matches
