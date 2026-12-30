"""Modelos de entrada da API. Toda validação de formulário passa por aqui."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from .db import slugify

Text80 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)]
Notes = Annotated[str, StringConstraints(max_length=4000)]
# strict: recusa texto e booleanos no lugar de números.
Axis = Annotated[float, Field(ge=-1_000_000, le=1_000_000, allow_inf_nan=False, strict=True)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def _no_explicit_null(cls, value: object, info) -> object:
        if value is None and info.field_name not in {"operator_id", "weapon_id", "profile_id"}:
            raise ValueError("Não pode ficar vazio.")
        return value


def _check_slug(value: str) -> str:
    if not slugify(value):
        raise ValueError("Use pelo menos uma letra ou número.")
    return value


class WeaponIn(Input):
    name: Text80
    category: Text80
    operators: list[Text80] = Field(default_factory=list, max_length=100)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        return _check_slug(value)

    @field_validator("operators")
    @classmethod
    def _operators(cls, value: list[str]) -> list[str]:
        return list({slugify(_check_slug(v)): v for v in value}.values())


class ProfileIn(Input):
    weapon_id: int
    operator_id: int | None = None
    label: Label = ""
    x: Axis = 0
    y: Axis = 0
    notes: Notes = ""


class ProfilePatch(Input):
    """Só os campos enviados mudam; X e Y são independentes."""

    weapon_id: int = 0
    operator_id: int | None = None
    label: Label = ""
    x: Axis = 0
    y: Axis = 0
    notes: Notes = ""

    @field_validator("weapon_id", mode="before")
    @classmethod
    def _weapon(cls, value: object) -> object:
        if value is None:
            raise ValueError("Escolha uma arma.")
        return value


class SelectionIn(Input):
    weapon_id: int | None = None
    profile_id: int | None = None


class ReferenceIn(Input):
    weapon_id: int | None


class AnalyzeIn(Input):
    image_id: int


class CropIn(Input):
    x: Annotated[int, Field(ge=0)]
    y: Annotated[int, Field(ge=0)]
    width: Annotated[int, Field(ge=1)]
    height: Annotated[int, Field(ge=1)]


class SettingsPatch(Input):
    yolo_confidence: Annotated[float, Field(ge=0.05, le=0.95)] = 0.5
    min_inliers: Annotated[int, Field(ge=8, le=200)] = 15
    autosave_ms: Annotated[int, Field(ge=200, le=5000)] = 600
    animations: bool = True
