"""Contratos públicos da ficha v1."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Id = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}$")]
Amount = Annotated[int, Field(ge=0, le=2147483647)]
Bonus = Annotated[int, Field(ge=-2147483647, le=2147483647)]
Name = Annotated[str, Field(min_length=1, max_length=120)]


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class AtlasLocationRef(Contract):
    location_id: Id


class Portrait(Contract):
    asset_id: Id
    x: float = Field(default=0.5, ge=0, le=1)
    y: float = Field(default=0.5, ge=0, le=1)
    zoom: float = Field(default=1, ge=1, le=4)


class Entry(Contract):
    id: Id
    favorite: bool = False
    order: Amount = 0
    tags: list[Id] = Field(default_factory=list)
    description_md: str = ""


class AttributeEntry(Contract):
    id: Id
    base: Amount
    manual_override: Amount | None = None


class ResourcePool(Contract):
    id: Id
    current: Amount
    manual_override: Amount | None = None
    silent_casting: bool = False


class MasteryTrack(Contract):
    track_id: Id
    tier_id: Id


class RankedEntry(Entry):
    tier_id: Id | None = None
    formula: Annotated[str, Field(max_length=1000)] | None = None
    costs: dict[Id, Amount] = Field(default_factory=dict)


class SkillOrSpell(RankedEntry):
    kind: Literal["skill", "spell"]
    name: Name
    category_id: Id


class EquipmentItem(RankedEntry):
    name: Name
    category_id: Id
    quantity: Amount = Field(ge=1)
    equipped: bool = False
    weight: Amount = 0
    attribute_bonuses: dict[Id, Bonus] = Field(default_factory=dict)


class SpecialTrait(Entry):
    name: Name
    attribute_bonuses: dict[Id, Bonus] = Field(default_factory=dict)


class CharacterSheet(Contract):
    schema_version: Literal[1]
    id: Id
    ruleset_id: Id
    ruleset_version: Amount = Field(ge=1)
    name: Name
    rank_id: Id
    alias: Name | None = None
    race: Name | None = None
    age: Amount | None = None
    origin: Name | None = None
    portrait: Portrait | None = None
    attributes: list[AttributeEntry]
    resources: list[ResourcePool]
    masteries: list[MasteryTrack]
    language_ids: list[Id]
    abilities: list[SkillOrSpell]
    equipment: list[EquipmentItem]
    traits: list[SpecialTrait]
    locations: list[AtlasLocationRef]
    biography_md: str


class Label(Contract):
    name: Name


class Rank(Label):
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    insignia: Name


class Formula(Label):
    base: Amount
    coefficients: dict[Id, Amount]
    minimum: Amount
    maximum: Amount
    load_coefficient: Bonus = 0


class ResourceRule(Formula):
    allows_silent_casting: bool = False


class AttributeRule(Label):
    minimum: Amount
    maximum: Amount


class SkillRule(Label):
    category_id: Id


class Ruleset(Contract):
    schema_version: Literal[1]
    id: Id
    version: Amount = Field(ge=1)
    attributes: dict[Id, AttributeRule]
    resources: dict[Id, ResourceRule]
    derived: dict[Id, Formula]
    schools: dict[Id, Label]
    styles: dict[Id, Label]
    tiers: dict[Id, Label]
    tier_order: list[Id]
    ranks: dict[Id, Rank]
    rank_order: list[Id]
    languages: dict[Id, Label]
    skill_categories: dict[Id, Label]
    skills: dict[Id, SkillRule]
    equipment_categories: dict[Id, Label]
