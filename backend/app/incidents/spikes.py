import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.incidents.buckets import BUCKET_MINUTES, bucket_of


@dataclass
class SpikeRule:
    window: int = 12        # buckets to compare with, 12 x 5 min = 1 hour
    z: float = 3.0
    min_count: int = 5      # fewer lines than this is never a spike


@dataclass
class Spike:
    service: str
    level: str
    start: str
    end: str               # end of the last bucket
    peak: int
    peak_z: float
    baseline: float


def fill(rows: list[tuple[str, int]], start: str, end: str) -> list[tuple[str, int]]:
    # missing buckets had no lines, they count as 0
    have = dict(rows)
    # a window can start at 10:27, buckets are at 10:25 and 10:30
    t, stop = datetime.fromisoformat(bucket_of(datetime.fromisoformat(start))), datetime.fromisoformat(end)
    out = []
    while t < stop:
        key = t.isoformat(timespec="minutes")
        out.append((key, have.get(key, 0)))
        t += timedelta(minutes=BUCKET_MINUTES)
    return out


def score(count: int, past: list[int], window: int) -> tuple[float, float]:
    """z score and baseline mean of one bucket against the buckets before it."""
    past = past[-window:]
    if len(past) < max(3, window // 3):
        return 0.0, float(count)
    mean = sum(past) / len(past)
    std = math.sqrt(sum((x - mean) ** 2 for x in past) / len(past))
    # quiet series: plain std is ~0 and every blip would look huge
    std = max(std, math.sqrt(mean), 1.0)
    return (count - mean) / std, mean


def detect(service: str, level: str, series: list[tuple[str, int]], rule: SpikeRule) -> list[Spike]:
    found: list[Spike] = []
    step = timedelta(minutes=BUCKET_MINUTES)
    normal: list[int] = []
    for bucket, count in series:
        z, mean = score(count, normal, rule.window)
        if count < rule.min_count or z < rule.z:
            normal.append(count)
            continue
        # spikes stay out of the baseline, else they hide
        end = (datetime.fromisoformat(bucket) + step).isoformat(timespec="minutes")
        last = found[-1] if found else None
        if last and last.end == bucket:
            last.end = end
            if z > last.peak_z:
                last.peak, last.peak_z = count, round(z, 2)
        else:
            found.append(Spike(service, level, bucket, end, count, round(z, 2), round(mean, 2)))
    return found
