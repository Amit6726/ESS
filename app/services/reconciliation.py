
from datetime import datetime
from difflib import SequenceMatcher
from itertools import combinations

from app.services.normalization import normalize_key

MATCH_THRESHOLD = 0.60
STRONG_MATCH_THRESHOLD = 0.85
AMBIGUITY_MARGIN = 0.08


def _tokens(value):
    return {
        token for token in normalize_key(value).split()
        if len(token) > 2
    }


def _title_score(a, b):
    left = normalize_key(a.get("title"))
    right = normalize_key(b.get("title"))

    if not left or not right:
        return 0.0

    return SequenceMatcher(None, left, right).ratio()


def _identity_score(crm, cal):
    company = _tokens(crm.get("client_company"))
    client = _tokens(crm.get("client_name"))

    calendar_title = _tokens(cal.get("title"))
    attendee_text = " ".join(cal.get("attendees") or [])
    attendees = _tokens(attendee_text)

    scores = []

    if company:
        scores.append(len(company & calendar_title) / len(company))
        scores.append(len(company & attendees) / len(company))

    if client:
        scores.append(len(client & attendees) / len(client))
        scores.append(len(client & calendar_title) / len(client))

    return max(scores, default=0.0)


def _time_difference_minutes(a, b):
    if not a or not b:
        return None

    try:
        first = datetime.strptime(a, "%H:%M")
        second = datetime.strptime(b, "%H:%M")

        difference = abs(int((first - second).total_seconds() / 60))
        return min(difference, 1440 - difference)

    except ValueError:
        return None


def score_candidate(crm, cal):
    if not crm.get("meeting_date"):
        return 0.0

    if crm.get("meeting_date") != cal.get("meeting_date"):
        return 0.0

    title_score = _title_score(crm, cal)
    identity_score = _identity_score(crm, cal)

    time_diff = _time_difference_minutes(
        crm.get("meeting_time"),
        cal.get("meeting_time"),
    )

    time_score = (
        0.5 if time_diff is None
        else max(0.0, 1 - time_diff / 240)
    )

    has_identity = bool(
        crm.get("client_name") or crm.get("client_company")
    )

    if not has_identity:
        if time_diff is None or time_diff > 60:
            return 0.0

        if title_score < 0.70:
            return 0.0

        return round(0.60 * title_score + 0.40 * time_score, 4)

    if identity_score < 0.30 and title_score < 0.55:
        return 0.0

    score = (
        0.45 * identity_score
        + 0.35 * title_score
        + 0.20 * time_score
    )

    return round(score, 4)


def find_duplicates(records):
    duplicates = []
    seen = {}

    for record in records:
        key = (
            record.get("meeting_date"),
            record.get("meeting_time"),
            normalize_key(record.get("title")),
            normalize_key(record.get("location")),
        )

        if not any(key):
            continue

        if key in seen:
            duplicates.append({
                "kept_source_id": seen[key],
                "duplicate_source_id": record.get("source_id"),
                "reason": "Exact normalized duplicate",
            })
        else:
            seen[key] = record.get("source_id")

    return duplicates


def find_duplicate_candidates(records):
    candidates = []

    for left, right in combinations(records, 2):
        if not left.get("meeting_date"):
            continue

        if left.get("meeting_date") != right.get("meeting_date"):
            continue

        minutes = _time_difference_minutes(
            left.get("meeting_time"),
            right.get("meeting_time"),
        )

        if minutes is None or minutes > 60:
            continue

        shared_attendees = (
            set(left.get("attendees") or [])
            & set(right.get("attendees") or [])
        )

        title_similarity = _title_score(left, right)

        if shared_attendees or title_similarity >= 0.72:
            candidates.append({
                "source_id_1": left.get("source_id"),
                "source_id_2": right.get("source_id"),
                "time_difference_minutes": minutes,
                "shared_attendees": sorted(shared_attendees),
                "reason": "Possible duplicate; manual review required",
            })

    return candidates


def reconcile_events(crm_records, calendar_records):
    candidates = []

    crm_scores = {}
    calendar_scores = {}

    for ci, crm in enumerate(crm_records):
        for ai, cal in enumerate(calendar_records):
            score = score_candidate(crm, cal)

            if score < MATCH_THRESHOLD:
                continue

            candidates.append((score, ci, ai))

            crm_scores.setdefault(ci, []).append(score)
            calendar_scores.setdefault(ai, []).append(score)

    candidates.sort(
        key=lambda item: (-item[0], item[1], item[2])
    )

    used_crm = set()
    used_calendar = set()
    matches = []
    review_candidates = []

    for score, ci, ai in candidates:
        if ci in used_crm or ai in used_calendar:
            continue

        crm_alternatives = sorted(
            crm_scores.get(ci, []), reverse=True
        )

        calendar_alternatives = sorted(
            calendar_scores.get(ai, []), reverse=True
        )

        crm_ambiguous = (
            len(crm_alternatives) > 1
            and crm_alternatives[0] - crm_alternatives[1]
            < AMBIGUITY_MARGIN
        )

        calendar_ambiguous = (
            len(calendar_alternatives) > 1
            and calendar_alternatives[0] - calendar_alternatives[1]
            < AMBIGUITY_MARGIN
        )

        status = (
            "needs_review"
            if crm_ambiguous or calendar_ambiguous
            else (
                "strong_match"
                if score >= STRONG_MATCH_THRESHOLD
                else "probable_match"
            )
        )

        match = {
            "crm": crm_records[ci],
            "calendar": calendar_records[ai],
            "confidence": score,
            "match_status": status,
        }

        matches.append(match)

        if status == "needs_review":
            review_candidates.append({
                "crm_source_id": crm_records[ci].get("source_id"),
                "calendar_source_id": calendar_records[ai].get("source_id"),
                "confidence": score,
                "reason": "Multiple similar matching candidates",
            })

        used_crm.add(ci)
        used_calendar.add(ai)

    return {
        "matches": matches,
        "unmatched_crm": [
            record for i, record in enumerate(crm_records)
            if i not in used_crm
        ],
        "unmatched_calendar": [
            record for i, record in enumerate(calendar_records)
            if i not in used_calendar
        ],
        "crm_duplicates": find_duplicates(crm_records),
        "calendar_duplicates": find_duplicates(calendar_records),
        "crm_duplicate_candidates": find_duplicate_candidates(crm_records),
        "calendar_duplicate_candidates": find_duplicate_candidates(calendar_records),
        "review_candidates": review_candidates,
    }
