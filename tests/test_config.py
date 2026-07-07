"""Unit tests for the static registries in ``ball_knowledge.config``.

No network, no model training — safe to run in CI.
"""

from ball_knowledge import config


def test_comp_seasons_nonempty_and_well_formed() -> None:
    assert config.COMP_SEASONS, "comp-season registry must be non-empty"
    for entry in config.COMP_SEASONS:
        assert entry["source"] in {config.STATSBOMB, config.WYSCOUT}
        assert entry["competition"] and entry["season"]


def test_position_maps_only_target_valid_buckets() -> None:
    combined = {**config.STATSBOMB_POSITION_MAP, **config.WYSCOUT_POSITION_MAP}
    for detailed, bucket in combined.items():
        assert bucket in config.POSITION_BUCKETS, f"{detailed!r} -> {bucket!r} is not a bucket"


def test_hand_tier_is_ordinal_and_static() -> None:
    assert set(config.HAND_TIER) == {1, 2, 3, 4}
    for _tier, players in config.HAND_TIER.items():
        for player in players:
            assert player["canonical"]
            assert isinstance(player["aliases"], list)


def test_minutes_thresholds_are_sane() -> None:
    assert config.DOMESTIC_MINUTES_FLOOR >= config.TOURNAMENT_LOW_N_MINUTES
    assert config.STRUCTURAL_ELITE_MINUTES > config.DOMESTIC_MINUTES_FLOOR
    assert 0 < config.MULTI_POSITION_THRESHOLD < 1
