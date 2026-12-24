from time import perf_counter

from .settings import DebugSettings


def load_world_timed(factory, map_data):
    if not DebugSettings.ENABLED:
        return factory(map_data)

    start = perf_counter()
    world = factory(map_data)

    print(f"[Loading] World: {perf_counter() - start:.3f}s", flush=True)

    return world


def report_world_batches(batches, world_meshes):
    if DebugSettings.ENABLED:
        original_count = sum(len(meshes) for meshes in batches.values())

        print("Original meshes:", original_count)
        print("World batches:", len(world_meshes))
