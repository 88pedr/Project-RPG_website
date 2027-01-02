"""Arena v1. Apenas contratos de transporte e invariantes locais."""
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, create_model, model_validator

Id = Annotated[str, Field(pattern='^[a-zA-Z0-9_-]{1,80}$')]
Name = Annotated[str, Field(min_length=1, max_length=120)]
Positive = Annotated[float, Field(gt=0)]
Distance = Annotated[float, Field(ge=0)]
Count = Annotated[int, Field(ge=0, le=9007199254740991)]
Ratio = Annotated[float, Field(ge=0, le=1)]
Faces = Literal[4,6,8,10,12,20,100]
Seed = Annotated[str, Field(pattern='^[0-9a-f]{32}$')]
UNDO_LIMIT = 20


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid', allow_inf_nan=False)


class Point(Contract):
    x: Distance
    y: Distance


class Box(Contract):
    left: Count
    top: Count
    right: Count
    bottom: Count

    @model_validator(mode='after')
    def area(self):
        if self.left >= self.right or self.top >= self.bottom:
            raise ValueError('Recorte vazio')
        return self


class GridConfig(Contract):
    kind: Literal['square','hex'] = 'square'
    cell_size_px: Positive
    meters_per_cell: Positive
    offset_x: float = 0
    offset_y: float = 0
    crop_box: Box | None = None
    vignette_enabled: bool = False
    opacity: Ratio = 1


ANALYSIS_ROUTES = {
    '/api/arena/{encounter_id}/map/analyze': 'map_ticket',
    '/app/arena/encounters/{encounter_id}/map/analyze': 'session',
}


class MapImage(Contract):
    """Adaptador HTTP interno. O corpo de rede é binário puro."""
    content_type: Literal['image/png', 'image/jpeg', 'image/webp']
    body: bytes = Field(min_length=1, repr=False)


class MapAnalysis(Contract):
    map_id: Id
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    confidence: Ratio
    suggested_crop_box: Box | None
    cell_size_px: Positive | None
    offset_x: float
    offset_y: float
    cols: Count
    rows: Count

    @model_validator(mode='after')
    def check_grid(self):
        box = self.suggested_crop_box
        if box and (box.right > self.width or box.bottom > self.height):
            raise ValueError('Recorte fora da imagem')
        if self.cell_size_px is None:
            if box or self.cols or self.rows or self.offset_x or self.offset_y:
                raise ValueError('Sugestão parcial sem tamanho de célula')
        elif not self.cols or not self.rows:
            raise ValueError('Grade sem células completas')
        return self


class MapConfig(Contract):
    map_id: Id
    grid: GridConfig
    location_id: Id | None = None
    weather: Name | None = None
    environment: Literal['day','night','dungeon'] = 'day'
    ambient: Ratio = 1


class Pool(Contract):
    current: Count
    maximum: Count

    @model_validator(mode='after')
    def bounds(self):
        if self.current > self.maximum:
            raise ValueError('Recurso acima do máximo')
        return self


class Condition(Contract):
    id: Id
    rounds_left: int = Field(gt=0)


class TokenState(Contract):
    id: Id
    name: Name
    center: Point
    character_id: Id | None = None
    controller_id: Id | None = None
    portrait_id: Id | None = None
    size: Literal[1,2,3] = 1
    border: Id | None = None
    aura_m: Distance = 0
    zoom: Positive = 1
    vision_m: Distance = 0
    movement_m: Distance | None = None
    dash_m: Distance | None = None
    spent_m: Distance = 0
    favorites: list[Id] = []
    layer: Literal['tokens','gm_only'] = 'tokens'
    resources: dict[Id,Pool] = {}
    conditions: list[Condition] = []
    hp_mode: Literal['hidden','bar_only','descriptive','exact'] = 'exact'
    hp_ratio: Ratio | None = None
    hp_description: Name | None = None

    @model_validator(mode='after')
    def disclosure(self):
        if self.hp_mode != 'exact' and 'hp' in self.resources:
            raise ValueError('HP restrito')
        if (self.hp_ratio is not None) != (self.hp_mode == 'bar_only'):
            raise ValueError('Barra incompatível')
        if (self.hp_description is not None) != (self.hp_mode == 'descriptive'):
            raise ValueError('Descrição incompatível')
        return self


class LayerConfig(Contract):
    id: Literal['map','terrain','tokens','effects','gm_only','lighting','pins']
    visible: bool
    locked: bool
    active: bool = False


class WallSegment(Contract):
    id: Id
    a: Point
    b: Point
    blocks_movement: bool = True
    blocks_light: bool = True
    blocks_vision: bool = True
    door: Literal['none','open','closed'] = 'none'

    @model_validator(mode='after')
    def length(self):
        if self.a == self.b:
            raise ValueError('Parede sem comprimento')
        return self


class LightSource(Contract):
    id: Id
    center: Point | None = None
    token_id: Id | None = None
    bright_m: Distance
    dim_m: Distance

    @model_validator(mode='after')
    def radii(self):
        if (self.center is None)==(self.token_id is None) or self.dim_m < self.bright_m:
            raise ValueError('Âncora ou alcance inválido')
        return self


Polygon = Annotated[list[Point], Field(min_length=3)]


class DifficultTerrainZone(Contract):
    id: Id
    polygon: Polygon
    multiplier: float = Field(ge=1)


class InitiativeEntry(Contract):
    token_id: Id
    score: int


class EncounterState(Contract):
    campaign_id: Id
    map: MapConfig
    tokens: list[TokenState]
    layers: list[LayerConfig]
    walls: list[WallSegment] = []
    lights: list[LightSource] = []
    terrain: list[DifficultTerrainZone] = []
    explored: list[Polygon] = []
    initiative: list[InitiativeEntry] = []
    round: int = Field(default=1,ge=1)
    turn: Count = 0
    gm_notes: list[str] = []

    @model_validator(mode='after')
    def references(self):
        for group in (self.tokens,self.layers,self.walls,self.lights,self.terrain):
            if len({x.id for x in group}) != len(group):
                raise ValueError('ID duplicado')
        ids = {t.id for t in self.tokens}
        order = [i.token_id for i in self.initiative]
        if len(set(order))!=len(order) or set(order)-ids or self.turn>=max(1,len(order)):
            raise ValueError('Iniciativa inválida')
        if any(l.token_id and l.token_id not in ids for l in self.lights):
            raise ValueError('Luz sem token')
        return self


class Roll(Contract):
    faces: Faces
    count: int = Field(ge=1,le=100)
    modifier: int = Field(default=0,ge=-1000000,le=1000000)
    skin: Id = 'default'
    secret_gm: bool = False


class DiceRollEvent(Roll):
    results: list[int]
    total: int
    physics_seed: Seed

    @model_validator(mode='after')
    def verify(self):
        if len(self.results)!=self.count or any(not 1<=v<=self.faces for v in self.results):
            raise ValueError('Faces inválidas')
        if sum(self.results)+self.modifier!=self.total:
            raise ValueError('Total inválido')
        return self


class Move(Contract):
    token_id: Id
    waypoints: list[Point] = Field(min_length=1,max_length=256)
    dash: bool = False


class Template(Contract):
    shape: Literal['circle','cone','line','square']
    origin: Point
    direction_deg: float = Field(ge=0,lt=360)
    range_m: Positive
    width_m: Positive | None = None
    angle_deg: float | None = Field(default=None,gt=0,le=360)

    @model_validator(mode='after')
    def dimensions(self):
        if self.shape=='line' and not self.width_m or self.shape=='cone' and not self.angle_deg:
            raise ValueError('Dimensão ausente')
        return self


class Vitals(Contract):
    token_id: Id
    resources: dict[Id,Pool] = Field(min_length=1)


class Conditions(Contract):
    token_id: Id
    conditions: list[Condition]


class Geometry(Contract):
    walls: list[WallSegment]
    lights: list[LightSource]
    terrain: list[DifficultTerrainZone]


class Order(Contract):
    entries: list[InitiativeEntry]


class Perspective(Contract):
    token_id: Id | None


class Error(Contract):
    code: Literal['INVALID','FORBIDDEN','STALE','NOT_FOUND','LIMIT','UNAVAILABLE']


class Empty(Contract):
    pass


EVENTS = dict(STATE_SNAPSHOT=EncounterState, MAP_CONFIG_UPDATE=MapConfig,
    TOKEN_CREATE=TokenState, TOKEN_MOVE=Move, TOKEN_UPDATE_VITALS=Vitals,
    TOKEN_CONDITION_UPDATE=Conditions, LAYER_UPDATE=LayerConfig,
    WALL_OR_LIGHT_UPDATE=Geometry, TURN_NEXT=Empty, TURN_SET_INITIATIVE=Order,
    DICE_ROLL_3D=DiceRollEvent, DICE_REQUEST=Roll, PING_MAP=Point,
    GM_FOCUS_CAMERA=Point, AOE_TEMPLATE_PREVIEW=Template, UNDO=Empty,
    VIEW_AS=Perspective, RESYNC=Empty, ERROR=Error)


class Metadata(Contract):
    version: Literal[1]
    event_id: Id
    revision: Count


class Envelope(Contract):
    encounter_id: Id


def message(kind, model):
    payload = create_model(kind+'Payload', __base__=Metadata, data=(model, ...))
    return create_model(kind, __base__=Envelope, type=(Literal[kind], ...), payload=(payload, ...))


Wire = TypeAdapter(Annotated[Union[tuple(message(k,v) for k,v in EVENTS.items())],
                             Field(discriminator='type')])

if __name__ == '__main__':
    import json
    Path(__file__).with_name('ws_protocol.json').write_text(
        json.dumps(Wire.json_schema(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
