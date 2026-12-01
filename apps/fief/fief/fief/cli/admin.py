import asyncio
import functools
import os
from collections.abc import Callable, Coroutine
from typing import Any, ParamSpec, TypeVar

import dramatiq.cli
import typer
import uvicorn

import fief
from fief.db.main import create_main_engine
from fief.db.migration import migrate_schema
from fief.services.initializer import (
    AdminAPIKeyAlreadyExists,
    DefaultTenantDoesNotExist,
    Initializer,
    UserDoesNotExist,
)
from fief.services.user_manager import InvalidPasswordError, UserAlreadyExistsError
from fief.services.user_roles import UserRoleAlreadyExists
from fief.settings import settings

P = ParamSpec("P")
R = TypeVar("R")

PASSTHROUGH_CONTEXT_SETTINGS = {
    "allow_extra_args": True,
    "ignore_unknown_options": True,
}


def asyncio_command(f: Callable[P, Coroutine[Any, Any, R]]) -> Callable[P, R]:
    @functools.wraps(f)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return asyncio.run(f(*args, **kwargs))

    return wrapper


engine = create_main_engine()
initializer = Initializer(engine, settings)


def _exit_with_error(message: str) -> typer.Exit:
    typer.secho(message, fg="red")
    return typer.Exit(code=1)


def _default_tenant_error() -> typer.Exit:
    return _exit_with_error(
        "Default tenant does not exist. Please run 'fief migrate'"
    )


async def _create_admin(email: str, password: str | None) -> None:
    try:
        await initializer.create_admin(email, password)
    except DefaultTenantDoesNotExist as e:
        raise _default_tenant_error() from e
    except InvalidPasswordError as e:
        raise _exit_with_error(
            f"Invalid password: {', '.join(map(str, e.messages))}"
        ) from e
    typer.echo("Admin created")


async def _migrate() -> None:
    await migrate_schema(engine)
    await initializer.init_all()


async def _create_main_user() -> None:
    email = settings.fief_main_user_email
    if not email:
        typer.secho(
            "Admin email not provided in settings. Skipping its creation.",
            fg=typer.colors.YELLOW,
        )
        return

    password = settings.fief_main_user_password
    try:
        await _create_admin(
            email, password.get_secret_value() if password is not None else None
        )
    except UserAlreadyExistsError:
        typer.echo("Admin already exists")


async def _create_main_admin_api_key() -> None:
    token = settings.fief_main_admin_api_key
    if token is None:
        typer.secho(
            "Admin API key not provided in settings. Skipping its creation.",
            fg=typer.colors.YELLOW,
        )
        return

    try:
        await initializer.create_admin_api_key(token.get_secret_value())
    except AdminAPIKeyAlreadyExists:
        typer.secho("This admin API key already exists")
    else:
        typer.echo("Admin API key created")


async def _prepare_server(
    *, migrate: bool, create_main_user: bool, create_main_admin_api_key: bool
) -> None:
    if migrate:
        await _migrate()
    if create_main_user:
        await _create_main_user()
    if create_main_admin_api_key:
        await _create_main_admin_api_key()


def add_commands(app: typer.Typer) -> typer.Typer:
    @app.command("create-admin")
    @asyncio_command
    async def create_admin(
        user_email: str = typer.Option(..., help="The admin user email"),
        user_password: str = typer.Option(
            ...,
            prompt=True,
            confirmation_prompt=True,
            hide_input=True,
            help="The admin user password",
        ),
    ) -> None:
        try:
            await _create_admin(user_email, user_password)
        except UserAlreadyExistsError as e:
            raise _exit_with_error("User already exists") from e

    @app.command("create-admin-api-key")
    @asyncio_command
    async def create_admin_api_key(
        token: str = typer.Argument(..., help="The admin API key token"),
    ) -> None:
        try:
            await initializer.create_admin_api_key(token)
        except AdminAPIKeyAlreadyExists as e:
            raise _exit_with_error("Admin API key already exists") from e
        typer.echo("Admin API key created")

    @app.command("grant-admin-role")
    @asyncio_command
    async def grant_admin_role(
        user_email: str = typer.Argument(..., help="The user email"),
    ) -> None:
        try:
            await initializer.grant_admin_role(user_email)
        except DefaultTenantDoesNotExist as e:
            raise _default_tenant_error() from e
        except UserDoesNotExist as e:
            raise _exit_with_error("User does not exist") from e
        except UserRoleAlreadyExists as e:
            raise _exit_with_error("User already has the admin role") from e
        typer.echo("Admin role granted")

    @app.command("info")
    def info() -> None:
        typer.secho(f"Fief version: {fief.__version__}", bold=True)
        typer.secho("Settings", bold=True)
        for key, value in settings.model_dump().items():
            typer.echo(f"{key}: {value}")

    @app.command("migrate")
    @asyncio_command
    async def migrate() -> None:
        await _migrate()

    @app.command("run-server", context_settings=PASSTHROUGH_CONTEXT_SETTINGS)
    def run_server(
        ctx: typer.Context,
        host: str = "0.0.0.0",
        migrate: bool = True,
        create_main_user: bool = True,
        create_main_admin_api_key: bool = True,
        app: str = os.environ.get("FIEF_ASGI_APP_PATH", "fief.app:app"),
    ) -> None:
        asyncio.run(
            _prepare_server(
                migrate=migrate,
                create_main_user=create_main_user,
                create_main_admin_api_key=create_main_admin_api_key,
            )
        )
        uvicorn_ctx = uvicorn.main.make_context(None, [*ctx.args, app], parent=ctx)
        uvicorn_ctx.forward(uvicorn.main, app=app, host=host, port=settings.port)

    # --help must reach Dramatiq's own parser
    @app.command(
        "run-worker",
        context_settings=PASSTHROUGH_CONTEXT_SETTINGS,
        add_help_option=False,
    )
    def run_worker(
        ctx: typer.Context,
        worker: str = os.environ.get("FIEF_WORKER_PATH", "fief.worker"),
        scheduler: str = os.environ.get(
            "FIEF_SCHEDULER_PATH", "fief.scheduler:schedule"
        ),
    ) -> None:
        parser = dramatiq.cli.make_argument_parser()
        dramatiq.cli.main(parser.parse_args(ctx.args + [worker, f"-f{scheduler}"]))

    return app