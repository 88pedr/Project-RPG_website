from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DIRECTORY = Path(__file__).resolve().parents[2] / "contracts"
Unit = Annotated[float, Field(ge=0, le=1)]
Identifier = Annotated[str, Field(min_length=1, pattern=r"\S")]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False, frozen=True)


class Point(Model):
    x: Unit
    y: Unit


class Contract(Model):
    schema_version: Literal[1] = 1
    geometry_id: Literal["world-v1"] = "world-v1"


class WorldGeometry(Contract):
    width: Literal[1500] = 1500
    height: Literal[1020] = 1020
    origin: Literal["top-left"] = "top-left"
    coordinates: Literal["normalized"] = "normalized"


class MapViewport(Contract):
    center: Point = Field(default_factory=lambda: Point(x=0.5, y=0.5))
    zoom: float = Field(default=1, ge=0.25, le=25)


class LayerConfig(Contract):
    base: Literal["geographic", "political"] = "geographic"
    cities: bool = True
    borders: bool = True
    routes: bool = True
    party: bool = True
    events: bool = True


class Place(Model):
    category: Identifier = "Sem categoria"
    deprecated: bool = False
    substituto_id: Identifier | None = None
    name: Identifier
    continent_id: Identifier | None
    point: Point | None = None
    aliases: list[str] = Field(default_factory=list)
    lore: str = ""
    volume_refs: list[str] = Field(default_factory=list)


class CanonicalIndex(Contract):
    total: int | None = Field(default=None, ge=0)
    limit: int | None = Field(default=None, ge=1)
    offset: int = Field(default=0, ge=0)
    source_commit: str = Field(pattern="^[0-9a-f]{40}$")
    continents: dict[Identifier, Identifier]
    places: dict[Identifier, Place]

    @model_validator(mode="after")
    def validate_continents(self):
        if any(p.continent_id is not None and p.continent_id not in self.continents for p in self.places.values()):
            raise ValueError("Continente desconhecido")
        for key, place in self.places.items():
            if place.substituto_id is not None:
                target = self.places.get(place.substituto_id)
                if not place.deprecated or not target or target.deprecated:
                    raise ValueError(f"Substituto inválido para {key}")
        return self


class CampaignRecord(Contract):
    campaign_id: Identifier
    revision: int = Field(ge=0)


class LocationInput(Model):
    name: Identifier
    continent_id: Identifier
    point: Point
    category: Identifier = "Personalizada"
    lore: str = ""
    aliases: list[Identifier] = Field(default_factory=list)


class Location(LocationInput):
    id: Identifier
    version: int = Field(ge=1)


class PartyPosition(CampaignRecord):
    location_id: Identifier | None = None
    location_name: str | None = None
    timestamp: str | None = Field(default=None, json_schema_extra={"format": "date-time"})
    mover_id: int | None = None
    point: Point
    place_id: Identifier | None = None


class PinCreate(Contract):
    title: Identifier
    point: Point
    markdown: str = ""
    visibility: Literal["mestre", "jogador", "publico", "master", "players"] = "mestre"
    category: Identifier = Field(default="evento", max_length=80)
    continent_id: Identifier | None = None
    owner_id: int | None = Field(default=None, gt=0)


class Pin(CampaignRecord, PinCreate):
    id: Identifier
    visibility: Literal["mestre", "jogador", "publico", "master", "players"] = "master"

    def visible_to(self, user, role):
        return (role == "mestre" or self.visibility in ("publico", "players")
                or (self.visibility == "jogador" and self.owner_id == user))


class CampaignState(CampaignRecord):
    locations: dict[Identifier, Location] = Field(default_factory=dict)
    history: list[PartyPosition] = Field(default_factory=list)
    party: PartyPosition | None = None
    pins: list[Pin] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_membership(self):
        if any(key != loc.id for key, loc in self.locations.items()):
            raise ValueError("ID de localidade divergente")
        if any(pos.campaign_id != self.campaign_id for pos in self.history):
            raise ValueError("Histórico de outra campanha")
        if self.party and self.party.campaign_id != self.campaign_id:
            raise ValueError("Grupo de outra campanha")
        if any(pin.campaign_id != self.campaign_id for pin in self.pins):
            raise ValueError("Pin de outra campanha")
        if len({pin.id for pin in self.pins}) != len(self.pins):
            raise ValueError("Pin duplicado")
        return self


CONTRACTS = (WorldGeometry, CanonicalIndex, MapViewport, LayerConfig,
             CampaignState, PartyPosition, Pin)
