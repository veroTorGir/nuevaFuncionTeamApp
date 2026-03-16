#!/usr/bin/env bash
# deploy.sh — Script de deploy para TeamApp
#
# Uso:
#   ./deploy.sh                      Despliega con imagen actual (down + up)
#   ./deploy.sh --build              Construye nueva imagen (bump patch) y despliega
#   ./deploy.sh --build --minor      Bump de versión menor
#   ./deploy.sh --build --major      Bump de versión mayor
#   ./deploy.sh --build --tag X.Y.Z  Versión personalizada

set -euo pipefail

ENV_FILE=".env"
COMPOSE_FILE="docker-compose.yml"

# ──────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────

current_tag() {
    grep -E "^IMAGE_TAG=" "$ENV_FILE" | cut -d'=' -f2
}

bump_version() {
    local version=$1 bump=$2
    local major minor patch
    IFS='.' read -r major minor patch <<< "$version"
    case $bump in
        major) major=$((major + 1)); minor=0; patch=0 ;;
        minor) minor=$((minor + 1)); patch=0 ;;
        patch) patch=$((patch + 1)) ;;
    esac
    echo "${major}.${minor}.${patch}"
}

usage() {
    cat <<EOF
Uso: $0 [opciones]

  (sin opciones)       Despliega con la imagen actual (down + up)
  --build              Construye nueva imagen con bump de parche y despliega
  --build --major      Construye nueva imagen con bump de versión mayor
  --build --minor      Construye nueva imagen con bump de versión menor
  --build --patch      Construye nueva imagen con bump de versión de parche
  --build --tag X.Y.Z  Construye nueva imagen con versión específica
  -h, --help           Muestra esta ayuda
EOF
    exit 0
}

# ──────────────────────────────────────────
# Parsear argumentos
# ──────────────────────────────────────────

BUILD=false
BUMP_TYPE="patch"
CUSTOM_TAG=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --build|-b) BUILD=true; shift ;;
        --major)    BUMP_TYPE="major"; shift ;;
        --minor)    BUMP_TYPE="minor"; shift ;;
        --patch)    BUMP_TYPE="patch"; shift ;;
        --tag)
            if [[ -z "${2:-}" ]]; then
                echo "Error: --tag requiere un valor (ej: --tag 3.1.0)" >&2
                exit 1
            fi
            CUSTOM_TAG="$2"; shift 2
            ;;
        -h|--help) usage ;;
        *) echo "Argumento desconocido: $1" >&2; usage ;;
    esac
done

# ──────────────────────────────────────────
# Build (solo cuando se pide)
# ──────────────────────────────────────────

CURRENT_TAG=$(current_tag)

if [[ "$BUILD" == true ]]; then
    if [[ -n "$CUSTOM_TAG" ]]; then
        NEW_TAG="$CUSTOM_TAG"
    else
        NEW_TAG=$(bump_version "$CURRENT_TAG" "$BUMP_TYPE")
    fi

    echo "▶ Construyendo imagen teamapp:${NEW_TAG}..."
    docker build \
        --build-arg USER_ID="$(id -u)" \
        --build-arg GROUP_ID="$(id -g)" \
        -t "teamapp:${NEW_TAG}" \
        .

    echo "▶ Actualizando IMAGE_TAG en ${ENV_FILE}: ${CURRENT_TAG} → ${NEW_TAG}"
    sed -i "s/^IMAGE_TAG=.*/IMAGE_TAG=${NEW_TAG}/" "$ENV_FILE"

    DEPLOY_TAG="$NEW_TAG"
else
    DEPLOY_TAG="$CURRENT_TAG"
    echo "▶ Usando imagen existente teamapp:${DEPLOY_TAG}"
fi

# ──────────────────────────────────────────
# Deploy: down + up
# Se usa down+up en lugar de restart para garantizar el orden de inicio
# y evitar el error 502 de nginx al arrancar antes que gunicorn/daphne.
# ──────────────────────────────────────────

echo "▶ Deteniendo contenedores..."
docker compose -f "$COMPOSE_FILE" down

echo "▶ Iniciando contenedores..."
docker compose -f "$COMPOSE_FILE" up -d

echo ""
echo "✓ Deploy completado  |  imagen: teamapp:${DEPLOY_TAG}"
echo ""
docker compose -f "$COMPOSE_FILE" ps
