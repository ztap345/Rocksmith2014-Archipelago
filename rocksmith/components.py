"""Archipelago launcher registration, following the bundled client convention."""

from worlds.LauncherComponents import Component, Type, components, launch

from .items import GAME


def launch_client(*args: str) -> None:
    from .client.launcher import launch_client as run_client
    launch(run_client, name="Rocksmith 2014 Client", args=args)


components.append(Component("Rocksmith 2014 Client", func=launch_client, game_name=GAME,
                            component_type=Type.CLIENT, supports_uri=True))
