import pytest

from app.adapters.places import PlacesNotConfigured, UnconfiguredPlacesAdapter


async def test_places_adapter_is_an_explicit_fyp2_integration_point() -> None:
    adapter = UnconfiguredPlacesAdapter()
    assert adapter.configured is False
    with pytest.raises(PlacesNotConfigured):
        await adapter.nearby_oncology(24.86, 67.0, 5)
