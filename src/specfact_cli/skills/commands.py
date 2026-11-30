"""Core-owned module skill lifecycle; never imports or executes module workflows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer
from icontract import require

from specfact_cli.skills.discovery import discover_skills, resolve_skill
from specfact_cli.skills.installer import (
    SkillScope,
    canonical_root,
    install_skill,
    installed_skills,
    uninstall_skill,
    verify_skill,
)


app = typer.Typer(help="Discover and distribute verified module-owned agent skills.")
module_extension_app = typer.Typer()
module_extension_app.add_typer(app, name="skill")
ProjectOption = Annotated[
    Path, typer.Option("--project", help="Project used for module discovery and canonical export.")
]
ScopeOption = Annotated[SkillScope, typer.Option("--scope", help="Canonical project or user skill scope.")]


def _error(exc: OSError | ValueError) -> None:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(1)


@app.command("list")
@require(lambda project: isinstance(project, Path), "Project must be a path")
def list_skills(
    project: ProjectOption = Path("."),
    scope: ScopeOption = SkillScope.PROJECT,
    installed: Annotated[
        bool, typer.Option("--installed", help="List installed inventory instead of module assets.")
    ] = False,
) -> None:
    """List verified source provenance, or installed inventory with drift diagnostics."""
    try:
        if installed:
            for row in installed_skills(canonical_root(project, scope)):
                typer.echo(json.dumps(row, sort_keys=True))
            return
        discovery = discover_skills(project)
        for skill in discovery.skills:
            typer.echo(skill.inventory.model_dump_json())
        for diagnostic in discovery.rejected:
            typer.echo(f"Rejected module: {diagnostic}", err=True)
    except (OSError, ValueError) as exc:
        _error(exc)


@app.command("install")
@app.command("update")
@app.command("export")
@require(lambda project: isinstance(project, Path), "Project must be a path")
def materialize_skill(
    skill_id: str,
    project: ProjectOption = Path("."),
    scope: ScopeOption = SkillScope.PROJECT,
) -> None:
    """Copy verified source bytes to canonical scope; update only unchanged owned files."""
    try:
        skill = resolve_skill(project, skill_id)
        typer.echo(install_skill(skill, canonical_root(project, scope)))
    except (OSError, ValueError) as exc:
        _error(exc)


@app.command("verify", help="Verify installed inventory digests without executing skill content.")
@app.command("uninstall", help="Remove unchanged owned files and preserve unrecorded assets.")
@require(lambda project: isinstance(project, Path), "Project must be a path")
def inspect_installation(
    ctx: typer.Context,
    skill_id: str,
    project: ProjectOption = Path("."),
    scope: ScopeOption = SkillScope.PROJECT,
) -> None:
    """Verify or uninstall a skill using its installed inventory."""
    action = uninstall_skill if ctx.command.name == "uninstall" else verify_skill
    try:
        typer.echo(action(canonical_root(project, scope), skill_id))
    except (OSError, ValueError) as exc:
        _error(exc)
