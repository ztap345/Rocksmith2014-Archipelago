from worlds.generic.Rules import set_rule


def set_rules(world) -> None:
    for index in range(1, world.options.song_check_count.value + 1):
        location = world.multiworld.get_location(f"Song Check {index:02d}", world.player)
        set_rule(location, lambda state, required=index - 1: state.has("Song Unlock", world.player, required))
    world.multiworld.completion_condition[world.player] = lambda state: state.has("Encore Clear", world.player)
