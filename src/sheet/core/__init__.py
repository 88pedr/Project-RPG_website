"""Validação e projeção da ficha sem acesso à rede ou persistência."""
from ..schemas import CharacterSheet, Formula, Ruleset


def _unique(ids: list[str], path: str) -> set[str]:
    result = set(ids)
    if len(result) != len(ids):
        raise ValueError(f"{path}: IDs duplicados")
    return result


def validate_ruleset(ruleset: Ruleset) -> None:
    for path, order, entries in (
        ("tier_order", ruleset.tier_order, ruleset.tiers),
        ("rank_order", ruleset.rank_order, ruleset.ranks),
    ):
        if not entries or _unique(order, path) != entries.keys():
            raise ValueError(f"{path}: ordem deve enumerar todo o catálogo")
    if not ruleset.attributes or not ruleset.resources:
        raise ValueError("ruleset: atributos e recursos obrigatórios")
    if ruleset.schools.keys() & ruleset.styles.keys():
        raise ValueError("ruleset: IDs de escolas e estilos devem ser distintos")
    if {skill.category_id for skill in ruleset.skills.values()} - ruleset.skill_categories.keys():
        raise ValueError("skills: categoria desconhecida")
    for catalog in (ruleset.attributes, ruleset.resources, ruleset.derived):
        for entry_id, entry in catalog.items():
            if entry.minimum > entry.maximum:
                raise ValueError(f"{entry_id}: intervalo inválido")
            if isinstance(entry, Formula) and entry.coefficients.keys() - ruleset.attributes.keys():
                raise ValueError(f"{entry_id}: atributo desconhecido na fórmula")


def calculate_load(sheet: CharacterSheet) -> int:
    return sum(item.weight * item.quantity for item in sheet.equipment)


def calculate_bonuses(sheet: CharacterSheet, ruleset: Ruleset) -> dict[str, int]:
    bonuses = dict.fromkeys(ruleset.attributes, 0)
    for entry in [*sheet.equipment, *sheet.traits]:
        if entry.attribute_bonuses.keys() - bonuses.keys():
            raise ValueError(f"{entry.id}: atributo desconhecido no bônus")
    for entry in [*(item for item in sheet.equipment if item.equipped), *sheet.traits]:
        for key, value in entry.attribute_bonuses.items():
            bonuses[key] += value
    return bonuses


def _calculate(rule: Formula, attributes: dict[str, int], load: int) -> int:
    total = rule.base + sum(attributes[key] * weight for key, weight in rule.coefficients.items())
    return min(rule.maximum, max(rule.minimum, total + rule.load_coefficient * load))


def resolve_sheet(
    sheet: CharacterSheet, ruleset: Ruleset, location_ids: set[str]
) -> dict[str, dict[str, int]]:
    """Valida referências, limites e overrides e retorna valores calculados."""
    validate_ruleset(ruleset)
    if (sheet.ruleset_id, sheet.ruleset_version) != (ruleset.id, ruleset.version):
        raise ValueError("ruleset: identidade ou versão incompatível")
    for path, ids, allowed in (
        ("attributes", [e.id for e in sheet.attributes], ruleset.attributes.keys()),
        ("resources", [e.id for e in sheet.resources], ruleset.resources.keys()),
    ):
        if _unique(ids, path) != allowed:
            raise ValueError(f"{path}: deve enumerar todo o catálogo")
    if sheet.rank_id not in ruleset.ranks:
        raise ValueError("rank_id: desconhecido")
    if _unique(sheet.language_ids, "language_ids") - ruleset.languages.keys():
        raise ValueError("language_ids: idioma desconhecido")
    if _unique([ref.location_id for ref in sheet.locations], "locations") - location_ids:
        raise ValueError("locations: localidade desconhecida")
    _unique([e.track_id for e in sheet.masteries], "masteries")
    for entry in sheet.masteries:
        if entry.track_id not in (ruleset.schools.keys() | ruleset.styles.keys()) or entry.tier_id not in ruleset.tiers:
            raise ValueError(f"masteries.{entry.track_id}: trilha ou nível desconhecido")
    for entries in (sheet.abilities, sheet.equipment, sheet.traits):
        _unique([e.id for e in entries], "entries")
    for entry in sheet.abilities:
        categories = ruleset.schools if entry.kind == "spell" else ruleset.skill_categories
        if entry.category_id not in categories:
            raise ValueError(f"abilities.{entry.id}: categoria desconhecida")
    for entry in sheet.equipment:
        if entry.category_id not in ruleset.equipment_categories:
            raise ValueError(f"equipment.{entry.id}: categoria desconhecida")

    for entry in [*sheet.abilities, *sheet.equipment]:
        if entry.tier_id is not None and entry.tier_id not in ruleset.tiers:
            raise ValueError(f"{entry.id}: patente desconhecida")
        if entry.costs.keys() - ruleset.resources.keys():
            raise ValueError(f"{entry.id}: recurso desconhecido no custo")

    bonuses = calculate_bonuses(sheet, ruleset)
    load = calculate_load(sheet)
    attributes = {}
    for entry in sheet.attributes:
        rule = ruleset.attributes[entry.id]
        value = entry.base if entry.manual_override is None else entry.manual_override
        if not all(rule.minimum <= n <= rule.maximum for n in (entry.base, value)):
            raise ValueError(f"attributes.{entry.id}: fora dos limites")
        if entry.manual_override is None:
            value = min(rule.maximum, max(rule.minimum, value + bonuses[entry.id]))
        attributes[entry.id] = value
    maxima = {}
    for entry in sheet.resources:
        rule = ruleset.resources[entry.id]
        maximum = _calculate(rule, attributes, load) if entry.manual_override is None else entry.manual_override
        if not rule.minimum <= maximum <= rule.maximum or entry.current > maximum:
            raise ValueError(f"resources.{entry.id}: atual ou máximo fora dos limites")
        if entry.silent_casting and not rule.allows_silent_casting:
            raise ValueError(f"resources.{entry.id}: conjuração silenciosa indisponível")
        maxima[entry.id] = maximum
    return {
        "attributes": attributes,
        "resource_maxima": maxima,
        "derived": {key: _calculate(rule, attributes, load) for key, rule in ruleset.derived.items()},
    }
