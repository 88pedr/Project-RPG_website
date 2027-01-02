"""Rotas da demonstração para montagem na aplicação isolada."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from starlette.concurrency import run_in_threadpool

from ..schemas import CharacterSheet, Contract
from .persistence import MAX_BYTES, SheetError, SheetStore

_STATUS = dict(not_found=404, revision_conflict=409, invalid_sheet=422,
               corrupt_file=500, io_error=500, invalid_origin=403)


class SaveRequest(Contract):
    sheet: CharacterSheet
    expected_revision: str | None


def _error(code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=_STATUS[code])


async def _call(operation, *args):
    try:
        return await run_in_threadpool(operation, *args)
    except SheetError as exc:
        return _error(exc.code, str(exc))


def create_router(store: SheetStore, origin: str) -> APIRouter:
    router = APIRouter(prefix="/demo/api")
    host = origin.removeprefix("http://")

    async def read_write_body(request: Request) -> bytes:
        if request.headers.get("host") != host or request.headers.get("origin") != origin:
            raise SheetError("invalid_origin", "Origem da demonstração inválida.")
        if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
            raise SheetError("invalid_sheet", "Envie application/json.")
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_BYTES + 4096:
                raise SheetError("invalid_sheet", "Documento excede o limite.")
            body.extend(chunk)
        return bytes(body)

    @router.get("/sheets/{sheet_id}")
    async def load(sheet_id: str):
        return await _call(store.load_sheet, sheet_id)

    @router.put("/sheets/{sheet_id}")
    async def save(sheet_id: str, request: Request):
        try:
            payload = SaveRequest.model_validate_json((await read_write_body(request)).decode("utf-8"))
            if payload.sheet.id != sheet_id:
                raise SheetError("invalid_sheet", "O ID da ficha difere do ID da URL.")
        except SheetError as exc:
            return _error(exc.code, str(exc))
        except ValueError:
            return _error("invalid_sheet", "Documento de salvamento inválido.")
        return await _call(store.save_sheet, payload.sheet, payload.expected_revision)

    @router.post("/import")
    @router.post("/resolve")
    async def preview(request: Request):
        try:
            body = await read_write_body(request)
        except SheetError as exc:
            return _error(exc.code, str(exc))
        return await _call(store.import_sheet, body)

    @router.get("/sheets/{sheet_id}/export")
    async def export(sheet_id: str):
        result = await _call(store.export_sheet, sheet_id)
        if isinstance(result, Response):
            return result
        return Response(result, media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{sheet_id}.json"'})

    return router
