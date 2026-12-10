# syntax=docker/dockerfile:1
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Las variables VITE_* se incrustan en tiempo de compilacion.
ARG VITE_URL_BASE_API=/api/v1
ARG VITE_TIEMPO_ESPERA_API_MS=30000
ARG VITE_URL_MOSAICO_MAPA=https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png
ARG VITE_ATRIBUCION_MAPA=OpenStreetMap
ARG VITE_HABILITAR_SELECTOR_ROL_DEMO=true
ARG VITE_LATITUD_INICIAL_MAPA=19.0414
ARG VITE_LONGITUD_INICIAL_MAPA=-98.2063
ARG VITE_ZOOM_INICIAL_MAPA=12
ENV VITE_URL_BASE_API=$VITE_URL_BASE_API \
    VITE_TIEMPO_ESPERA_API_MS=$VITE_TIEMPO_ESPERA_API_MS \
    VITE_URL_MOSAICO_MAPA=$VITE_URL_MOSAICO_MAPA \
    VITE_ATRIBUCION_MAPA=$VITE_ATRIBUCION_MAPA \
    VITE_HABILITAR_SELECTOR_ROL_DEMO=$VITE_HABILITAR_SELECTOR_ROL_DEMO \
    VITE_LATITUD_INICIAL_MAPA=$VITE_LATITUD_INICIAL_MAPA \
    VITE_LONGITUD_INICIAL_MAPA=$VITE_LONGITUD_INICIAL_MAPA \
    VITE_ZOOM_INICIAL_MAPA=$VITE_ZOOM_INICIAL_MAPA

# Ejecuta ESLint y despues compila con Vite.
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=5 \
    CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1
