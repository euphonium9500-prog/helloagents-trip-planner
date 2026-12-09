ARG DOCKER_LIBRARY=m.daocloud.io/docker.io/library
FROM ${DOCKER_LIBRARY}/node:20-alpine AS build
ARG NPM_REGISTRY=https://registry.npmmirror.com
ENV npm_config_registry=${NPM_REGISTRY}
WORKDIR /app
COPY package.json package-lock.json ./
# Lockfile URLs otherwise keep pointing at npmjs.org despite the registry setting.
RUN node -e "const fs = require('fs'); const p = 'package-lock.json'; fs.writeFileSync(p, fs.readFileSync(p, 'utf8').replaceAll('https://registry.npmjs.org', process.env.npm_config_registry.replace(/\/$/, '')))" \
    && npm ci
COPY . .
ARG VITE_AMAP_WEB_JS_KEY
ENV VITE_API_BASE_URL=/ \
    VITE_AMAP_WEB_JS_KEY=${VITE_AMAP_WEB_JS_KEY}
RUN npm run build

FROM ${DOCKER_LIBRARY}/nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
