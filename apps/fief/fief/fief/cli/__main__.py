import typer
import typer.core

# Bundled by Typer or the standalone package, depending on its version
from pydantic import ValidationError

from fief.cli import quickstart

try:
    from typer._click.exceptions import UsageError
except ImportError:
    from click.exceptions import UsageError

settings_validation_errors: ValidationError | None = None


class CustomUnknownCommandGroup(typer.core.TyperGroup):
    def resolve_command(self, ctx, args):
        try:
            return super().resolve_command(ctx, args)
        except UsageError as e:
            if settings_validation_errors is not None:
                typer.echo(
                    f"{typer.style('Some settings are invalid or missing.', fg='red')}\n"
                    f"{str(settings_validation_errors)}",
                    err=True,
                )
                raise typer.Exit(code=1) from e
            raise


app = typer.Typer(
    help="Commands to manage your Fief instance.", cls=CustomUnknownCommandGroup
)
app = quickstart.add_commands(app)

try:
    from fief.cli.admin import add_commands

    app = add_commands(app)
except ValidationError as e:
    settings_validation_errors = e

if __name__ == "__main__":
    app()