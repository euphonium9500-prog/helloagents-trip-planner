ARG DOCKER_LIBRARY=m.daocloud.io/docker.io/library
FROM ${DOCKER_LIBRARY}/python:3.12-slim

ARG PYPI_INDEX_URL=https://mirrors.huaweicloud.com/repository/pypi/simple
ARG PYPI_FALLBACK_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_CONSTRAINT=/opt/amap-constraints.txt \
    PIP_INDEX_URL=${PYPI_INDEX_URL} \
    UV_DEFAULT_INDEX=${PYPI_INDEX_URL}

WORKDIR /app/backend
COPY requirements.txt docker-constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c docker-constraints.txt \
    || pip install --no-cache-dir --index-url "${PYPI_FALLBACK_INDEX_URL}" -r requirements.txt -c docker-constraints.txt

# uvx runs the map server in its own environment; prefetch and constrain it too.
COPY amap-constraints.txt /opt/amap-constraints.txt
RUN (AMAP_MAPS_API_KEY=build-check uvx --from amap-mcp-server python -c "from amap_mcp_server import main" \
      && printf '%s\n' "${PYPI_INDEX_URL}" > /opt/amap-index) \
    || (AMAP_MAPS_API_KEY=build-check UV_DEFAULT_INDEX="${PYPI_FALLBACK_INDEX_URL}" uvx --from amap-mcp-server python -c "from amap_mcp_server import main" \
      && printf '%s\n' "${PYPI_FALLBACK_INDEX_URL}" > /opt/amap-index)
COPY --chmod=755 docker-uvx.sh /opt/bin/uvx
ENV PATH="/opt/bin:${PATH}"

COPY app ./app
COPY migrations ./migrations
COPY alembic.ini docker-entrypoint.py ./
EXPOSE 8000
CMD ["python", "docker-entrypoint.py"]
