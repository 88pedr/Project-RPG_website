FROM python:3.13-slim-bookworm AS python

FROM rust:1.90-slim-bookworm AS rust
# Usa o mesmo Python para compilar o módulo e para executar a API.
COPY --from=python /usr/local/ /usr/local/
ENV LD_LIBRARY_PATH=/usr/local/lib
WORKDIR /build
COPY src/CORE/rust/Cargo.toml src/CORE/rust/Cargo.lock src/CORE/rust/pyproject.toml ./
COPY src/CORE/rust/src/ ./src/
RUN cargo test --locked
RUN python -m pip wheel --no-cache-dir --no-deps --wheel-dir=/wheels .

FROM python AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /site/src/CORE/python
COPY src/CORE/python/requirements.txt ./
COPY --from=rust /wheels/ /wheels/
RUN python -m pip install --no-cache-dir -r requirements.txt /wheels/*.whl
COPY src/CORE/python/main.py ./
COPY src/CORE/python/db.py src/CORE/python/recuperacao.py src/CORE/python/catalogo.py src/CORE/python/sessao.py src/CORE/python/ficha.py src/CORE/python/foto.py ./
COPY src/ATLAS/ /site/src/ATLAS/
COPY storage/atlas/catalog/index.json /site/storage/atlas/catalog/index.json
COPY storage/atlas/catalog/records.json /site/storage/atlas/catalog/records.json
RUN install -d -m 700 -o 10001 -g 10001 /site/storage/atlas/campaigns
COPY src/CORE/python/grimorio.py ./
COPY src/sheet/ /site/src/sheet/
COPY data/rulesets/mushoku_default.json /site/data/rulesets/
COPY src/APP/ /site/src/APP/
COPY images/ /site/images/

FROM runtime AS testes
COPY src/CORE/python/requirements-dev.txt ./
RUN python -m pip install --no-cache-dir -r requirements-dev.txt
COPY src/CORE/python/tests/ ./tests/
USER 10001:10001
RUN python -m unittest discover -s tests -v

FROM runtime AS site
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
