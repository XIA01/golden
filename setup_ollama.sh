#!/bin/bash

# Setup script para Gödel + Ollama
# Instala todo lo necesario y verifica la configuración

echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  GÖDEL + OLLAMA - SETUP                   ║"
echo "╚════════════════════════════════════════════════════════════╝"

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Paso 1: Verificar Ollama instalado
echo -e "\n${BLUE}[1/4] Verificando Ollama...${NC}"

if command -v ollama &> /dev/null; then
    echo -e "${GREEN}✓ Ollama está instalado${NC}"
    ollama --version
else
    echo -e "${RED}✗ Ollama NO está instalado${NC}"
    echo -e "${YELLOW}Descargalo desde: https://ollama.ai/download${NC}"
    exit 1
fi

# Paso 2: Verificar conda environment
echo -e "\n${BLUE}[2/4] Verificando environment conda...${NC}"

if conda env list | grep -q godel-crew; then
    echo -e "${GREEN}✓ Environment godel-crew existe${NC}"
else
    echo -e "${YELLOW}Creando environment godel-crew...${NC}"
    conda env create -f environment.yml -y
fi

# Paso 3: Verificar modelos disponibles
echo -e "\n${BLUE}[3/4] Verificando modelos Ollama...${NC}"

python3 << EOF
import requests
import sys

try:
    response = requests.get("http://localhost:11434/api/tags")
    if response.status_code == 200:
        data = response.json()
        models = [m['name'].split(':')[0] for m in data.get('models', [])]
        if models:
            print(f"\033[0;32m✓ Modelos disponibles: {', '.join(models)}\033[0m")
        else:
            print("\033[1;33m⚠ No hay modelos descargados\033[0m")
    else:
        print("\033[0;31m✗ Ollama no está corriendo\033[0m")
        print("\033[1;33mEjecuta en otra terminal: ollama serve\033[0m")
        sys.exit(1)
except Exception as e:
    print("\033[0;31m✗ No se puede conectar a Ollama\033[0m")
    print("\033[1;33mEjecuta en otra terminal: ollama serve\033[0m")
    sys.exit(1)
EOF

# Paso 4: Instrucciones finales
echo -e "\n${BLUE}[4/4] Setup completado${NC}"

echo -e "\n${GREEN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                 PRÓXIMOS PASOS                            ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════╝${NC}"

echo -e "\n${YELLOW}1. Si NO tienes modelo descargado:${NC}"
echo "   $ ollama pull mistral"
echo "   (o: neural-chat, zephyr)"

echo -e "\n${YELLOW}2. En una NUEVA terminal, ejecuta:${NC}"
echo "   $ ollama serve"
echo "   (déjalo corriendo)"

echo -e "\n${YELLOW}3. En OTRA terminal:${NC}"
echo "   $ conda activate godel-crew"
echo "   $ python godel_ollama.py"

echo -e "\n${GREEN}✓ ¡Sistema listo para usar!${NC}\n"
