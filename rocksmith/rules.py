from worlds.generic.Rules import set_rule
from .progression import ENCORE_LOCATION_NAME
from .accuracy import star_name
from .progressive import access_name


def set_rules(world) -> None:
    data = world.fill_slot_data()
    for index in range(1, world.options.song_check_count.value + 1):
        location = world.multiworld.get_location(f"Song Check {index:02d}", world.player)
        if index not in world.starting_songs:
            set_rule(location, lambda state, name=access_name(data, index): state.has(name, world.player))
            for tier in range(1, len(world.accuracy_thresholds) + 1):
                set_rule(world.get_location(star_name(index, tier)),
                         lambda state, name=access_name(data, index): state.has(name, world.player))
    required = [world.get_location(f"Song Check {index:02d}") for index in world.goal_songs]
    if world.options.goal_requires_all_accuracy_stars:
        required.extend(world.get_location(star_name(index, tier)) for index in world.goal_songs
                        for tier in range(1, len(world.accuracy_thresholds) + 1))
    set_rule(world.get_location(ENCORE_LOCATION_NAME), lambda state: all(location.can_reach(state) for location in required))
    world.multiworld.completion_condition[world.player] = lambda state: state.has("Encore Clear", world.player)
