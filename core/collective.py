"""The Creator Collective's shared content and form options.

Loaded from the same JSON file the React page and both forms render from, so
the options a visitor can pick and the values this server accepts cannot drift
apart. A mismatch would mean a creator ticks a niche the API then rejects.
"""

import json
import os

from django.conf import settings

_PATH = os.path.join(
    settings.BASE_DIR, 'frontend', 'src', 'data', 'creatorCollective.json'
)

with open(_PATH, encoding='utf-8') as _f:
    _DATA = json.load(_f)

PAGE = _DATA['page']
PATH = f"/{PAGE['slug']}/"

# (value, label) pairs, in the order the form shows them.
NICHES = [(o['value'], o['label']) for o in _DATA['niches']]
AUDIENCE_SIZES = [(o['value'], o['label']) for o in _DATA['audienceSizes']]
BRIEF_TIMELINES = [(o['value'], o['label']) for o in _DATA['briefTimelines']]

NICHE_LABELS = dict(NICHES)
AUDIENCE_SIZE_LABELS = dict(AUDIENCE_SIZES)
BRIEF_TIMELINE_LABELS = dict(BRIEF_TIMELINES)
