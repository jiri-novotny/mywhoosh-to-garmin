"""Virtual-ride platforms whose FIT files can be merged into a watch recording.

The merge itself is platform independent (it only needs per-second records with
GPS/altitude/speed/distance); a source only decides how the merged activity is
named and how its files are recognised.
"""

import os
from dataclasses import dataclass
from typing import Dict, Optional

from services.fit_codec import read_fit

GARMIN_MANUFACTURER = 1


@dataclass(frozen=True)
class RideSource:
    key: str
    label: str
    prefix: str             # every activity name starts with this
    place_template: str     # name built from Garmin's location name when nothing better is known

    def with_prefix(self, title: str) -> str:
        return title if title.startswith(self.prefix) else self.prefix + title

    def strip_prefix(self, title: Optional[str]) -> Optional[str]:
        if title and title.startswith(self.prefix):
            title = title[len(self.prefix):]
        return title or None


MYWHOOSH = RideSource('mywhoosh', 'MyWhoosh', 'MyWhoosh - ', 'MyWhoosh - {place}')
VELOPOPULI = RideSource('velopopuli', 'VeloPopuli', 'VeloPopuli - ', 'VeloPopuli - {place} Virtual Ride')

SOURCES: Dict[str, RideSource] = {s.key: s for s in (MYWHOOSH, VELOPOPULI)}


def detect_source(path: str) -> RideSource:
    """Guess the platform of a FIT file.

    MyWhoosh files carry a 'mywhoosh.whoosh...' developer application id.
    VeloPopuli files have no marker (manufacturer 'development'), so they are
    recognised by their download filename 'velopopuli-....fit'.
    Unknown files are treated as MyWhoosh (the tool's original source).
    """
    with open(path, 'rb') as f:
        if b'mywhoosh' in f.read():
            return MYWHOOSH
    if os.path.basename(path).lower().startswith('velopopuli'):
        return VELOPOPULI
    return MYWHOOSH


def is_platform_upload(path: str) -> bool:
    """True if a FIT file comes from a virtual-ride platform, not a Garmin device.

    MyWhoosh files uploaded by the old flow claim to be a Garmin device, but keep
    MyWhoosh's developer data; other platforms keep their own manufacturer.
    Merged activities are the watch's own file, so they are not platform uploads.
    """
    with open(path, 'rb') as f:
        if b'mywhoosh' in f.read():
            return True
    file_ids = read_fit(path).messages(0)
    return bool(file_ids) and file_ids[0].get(1) != GARMIN_MANUFACTURER
