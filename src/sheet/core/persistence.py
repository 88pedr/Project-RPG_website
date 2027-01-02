"""Persistência JSON da demonstração em um processo."""
import hashlib
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import TypedDict

from pydantic import TypeAdapter

from ..schemas import CharacterSheet, Id, Ruleset
from . import resolve_sheet, validate_ruleset

_id = TypeAdapter(Id)
MAX_BYTES = 1024 * 1024


class Snapshot(TypedDict):
    sheet: dict
    resolved: dict[str, dict[str, int]]
    revision: str | None


class SheetError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class SheetStore:
    def __init__(self, demo_dir: Path, seed_dir: Path, ruleset: Ruleset, location_ids: set[str]):
        validate_ruleset(ruleset)
        if not demo_dir.is_absolute() or demo_dir.resolve() != demo_dir or not demo_dir.is_dir():
            raise ValueError("demo_dir deve ser absoluto, existente e sem links")
        self.demo_dir = demo_dir
        self.seed_dir = seed_dir
        self.ruleset = ruleset
        self.location_ids = frozenset(location_ids)
        self._lock = Lock()

    def _project(self, sheet: CharacterSheet, revision: str | None = None) -> Snapshot:
        return {
            "sheet": sheet.model_dump(mode="json"),
            "resolved": resolve_sheet(sheet, self.ruleset, self.location_ids),
            "revision": revision,
        }

    def import_sheet(self, content: bytes) -> Snapshot:
        try:
            if len(content) > MAX_BYTES:
                raise ValueError("Ficha excede 1 MiB")
            return self._project(CharacterSheet.model_validate_json(content.decode("utf-8")))
        except ValueError as exc:
            raise SheetError("invalid_sheet", "JSON inválido ou ficha incompatível com as regras.") from exc

    @staticmethod
    def _encode(snapshot: Snapshot) -> bytes:
        sheet = CharacterSheet.model_validate(snapshot["sheet"])
        return (sheet.model_dump_json(indent=2) + "\n").encode("utf-8")

    @staticmethod
    def _read(path: Path, saved: bool) -> tuple[bytes, str | None]:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise SheetError("corrupt_file", "A ficha precisa ser um arquivo regular.")
            content = stream.read(MAX_BYTES + 1)
        return content, hashlib.sha256(content).hexdigest() if saved else None

    def _load(self, path: Path, sheet_id: str, saved: bool) -> Snapshot:
        try:
            content, revision = self._read(path, saved)
            snapshot = self.import_sheet(content)
            if snapshot["sheet"]["id"] != sheet_id:
                raise ValueError("Identidade incompatível")
        except (SheetError, ValueError) as exc:
            raise SheetError("corrupt_file", "O arquivo da ficha é inválido.") from exc
        snapshot["revision"] = revision
        return snapshot

    @staticmethod
    def _filename(sheet_id: str) -> str:
        try:
            return _id.validate_python(sheet_id, strict=True) + ".json"
        except ValueError as exc:
            raise SheetError("invalid_sheet", "ID de ficha inválido.") from exc

    def load_sheet(self, sheet_id: str) -> Snapshot:
        filename = self._filename(sheet_id)
        try:
            try:
                return self._load(self.demo_dir / filename, sheet_id, True)
            except FileNotFoundError:
                return self._load(self.seed_dir / filename, sheet_id, False)
        except FileNotFoundError as exc:
            raise SheetError("not_found", "Ficha não encontrada.") from exc
        except OSError as exc:
            raise SheetError("io_error", "Falha ao ler a ficha.") from exc

    def export_sheet(self, sheet_id: str) -> bytes:
        return self._encode(self.load_sheet(sheet_id))

    def save_sheet(self, sheet: CharacterSheet, expected_revision: str | None) -> Snapshot:
        filename = self._filename(sheet.id)
        try:
            snapshot = self._project(CharacterSheet.model_validate(sheet.model_dump()))
        except ValueError as exc:
            raise SheetError("invalid_sheet", "Ficha incompatível com as regras.") from exc
        content = self._encode(snapshot)
        if len(content) > MAX_BYTES:
            raise SheetError("invalid_sheet", "Ficha excede 1 MiB.")

        path = self.demo_dir / filename
        with self._lock:
            try:
                try:
                    current = self._load(path, sheet.id, True)["revision"]
                except FileNotFoundError:
                    current = None
                if current != expected_revision:
                    raise SheetError("revision_conflict", "A ficha mudou. Recarregue antes de salvar.")
                temporary = None
                try:
                    with NamedTemporaryFile(dir=self.demo_dir, delete=False) as stream:
                        temporary = Path(stream.name)
                        stream.write(content)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, path)
                    temporary = None
                    fd = os.open(self.demo_dir, os.O_DIRECTORY)
                    try:
                        os.fsync(fd)
                    finally:
                        os.close(fd)
                finally:
                    if temporary is not None:
                        temporary.unlink(missing_ok=True)
            except OSError as exc:
                raise SheetError("io_error", "Falha ao gravar a ficha.") from exc
        snapshot["revision"] = hashlib.sha256(content).hexdigest()
        return snapshot
