# syntax=docker/dockerfile:1
FROM node:26.13.1-trixie-slim AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-fund --no-audit
COPY config/palette.yaml /config/palette.yaml
COPY web/ ./
RUN npm run build

FROM nginx:1.30.8-alpine
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
COPY web/proxy_headers.inc /etc/nginx/conf.d/proxy_headers.inc
COPY --from=build /web/dist /usr/share/nginx/html
