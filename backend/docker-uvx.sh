#!/bin/sh
# MCP transports may filter environment variables. Apply constraints explicitly.
read -r amap_index < /opt/amap-index
exec /usr/local/bin/uvx --offline --default-index "$amap_index" --constraint /opt/amap-constraints.txt "$@"
