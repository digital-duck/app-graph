from fief.models import Theme
from fief.repositories import ThemeRepository


async def init_default_theme(repository: ThemeRepository):
    if await repository.get_default() is None:
        await repository.create(Theme.build_default())