from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class NearbyPlace:
    name: str
    address: str
    latitude: float
    longitude: float
    distance_km: float


class PlacesAdapter(Protocol):
    @property
    def configured(self) -> bool: ...

    async def nearby_oncology(
        self, latitude: float, longitude: float, limit: int
    ) -> list[NearbyPlace]: ...


class PlacesNotConfigured(RuntimeError):
    pass


class UnconfiguredPlacesAdapter:
    @property
    def configured(self) -> bool:
        return False

    async def nearby_oncology(
        self, latitude: float, longitude: float, limit: int
    ) -> list[NearbyPlace]:
        raise PlacesNotConfigured(
            "Places API ranking arrives in FYP-II; MAPS_API_KEY is not used yet"
        )
