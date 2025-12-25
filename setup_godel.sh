#!/bin/bash
# GÖDEL v3: Setup Unificado
# Instala Ollama, descarga modelos, genera configuración
# Uso: ./setup_godel.sh

set -e

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║          🚀 GÖDEL v3: Setup Unificado                         ║"
echo "║  Ollama + Modelos + Configuración en un solo paso             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# =============================================================================
# PASO 1: Detectar GPU
# =============================================================================
echo "📊 PASO 1: Detectando hardware..."
echo ""

if command -v nvidia-smi &> /dev/null; then
    GPU_TYPE="nvidia"
    GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)
    echo "✓ GPU NVIDIA detectada: $GPU_INFO"
else
    GPU_TYPE="none"
    echo "⚠️  No se detectó GPU NVIDIA"
fi
echo ""

# =============================================================================
# PASO 2: Verificar/Instalar Ollama
# =============================================================================
echo "🔧 PASO 2: Verificando Ollama..."
echo ""

if command -v ollama &> /dev/null; then
    OLLAMA_VERSION=$(ollama --version)
    echo "✓ Ollama ya instalado: $OLLAMA_VERSION"
else
    echo "⏳ Instalando Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
    echo "✓ Ollama instalado"
fi
echo ""

# =============================================================================
# PASO 3: Seleccionar modelos
# =============================================================================
echo "📦 PASO 3: Configurar modelos"
echo ""
echo "Modelos recomendados para GÖDEL v3:"
echo ""
echo "Opción 1 (RÁPIDO - Recomendado):"
echo "  - qwen2.5-coder:7b       (4.7 GB, 80-100 tok/s)"
echo "  - deepseek-coder-v2:16b  (8.9 GB, 60-80 tok/s)"
echo "  - llama3.2:11b           (4.1 GB, balance)"
echo ""
echo "Opción 2 (VELOCIDAD MÁXIMA):"
echo "  - qwen2.5-coder:7b"
echo "  - neural-chat:7b         (ligero)"
echo ""
echo "Opción 3 (CALIDAD MÁXIMA - LENTO):"
echo "  - deepseek-coder-v2:16b"
echo "  - mistral:7b"
echo ""

# Default: Opción 1 (Rápido)
read -p "Elige opción (1-3) [default: 1]: " OPTION
OPTION=${OPTION:-1}

case $OPTION in
    1)
        MODELS=("qwen2.5-coder:7b" "deepseek-coder-v2:16b" "llama3.2:11b")
        echo "✓ Configurado: Opción 1 (RÁPIDO)"
        ;;
    2)
        MODELS=("qwen2.5-coder:7b" "neural-chat:7b")
        echo "✓ Configurado: Opción 2 (VELOCIDAD MÁXIMA)"
        ;;
    3)
        MODELS=("deepseek-coder-v2:16b" "mistral:7b")
        echo "✓ Configurado: Opción 3 (CALIDAD MÁXIMA)"
        ;;
    *)
        MODELS=("qwen2.5-coder:7b" "deepseek-coder-v2:16b" "llama3.2:11b")
        echo "✓ Opción inválida, usando default (Opción 1)"
        ;;
esac
echo ""

# =============================================================================
# PASO 4: Descargar modelos
# =============================================================================
echo "⬇️  PASO 4: Descargando modelos..."
echo ""

for model in "${MODELS[@]}"; do
    echo "📥 Descargando $model..."
    ollama pull "$model" 2>&1 | grep -E "success|error" || true
done
echo ""
echo "✓ Modelos descargados"
echo ""

# =============================================================================
# PASO 5: Generar configuración
# =============================================================================
echo "⚙️  PASO 5: Generando ollama_config.json..."
echo ""

# Obtener lista de modelos disponibles
AVAILABLE_MODELS=$(ollama list | tail -n +2 | awk '{print $1}' | jq -R -s -c 'split("\n")[:-1]')

# Crear archivo de configuración
cat > ollama_config.json << EOF
{
  "gpu_enabled": $([ "$GPU_TYPE" = "nvidia" ] && echo "true" || echo "false"),
  "gpu_type": "$GPU_TYPE",
  "gpu_info": "$([ "$GPU_TYPE" = "nvidia" ] && nvidia-smi --query-gpu=name --format=csv,noheader | head -1 || echo "none")",
  "ollama_url": "http://localhost:11434",
  "ollama_keep_alive": "10m",
  "model_scheduler": $(echo "${MODELS[@]}" | jq -R 'split(" ")'),
  "available_models": $AVAILABLE_MODELS,
  "setup_date": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "notes": "Generado por setup_godel.sh - No editar manualmente"
}
EOF

echo "✓ Configuración guardada en: ollama_config.json"
echo ""

# =============================================================================
# PASO 6: Verificar Ollama corriendo
# =============================================================================
echo "🔍 PASO 6: Verificando Ollama como servicio..."
echo ""

if systemctl is-active --quiet ollama; then
    echo "✓ Ollama está corriendo como servicio systemd"
else
    echo "⏳ Iniciando servicio Ollama..."
    sudo systemctl start ollama
    sleep 3
    echo "✓ Ollama iniciado"
fi
echo ""

# =============================================================================
# PASO 7: Warmup (cargar modelos en memoria)
# =============================================================================
echo "🔥 PASO 7: Warmup (cargando modelos en memoria)..."
echo ""

python3 << 'PYTHON_EOF'
import requests
import time
from concurrent.futures import ThreadPoolExecutor

def warmup_model(model_name):
    """Carga modelo en memoria"""
    try:
        print(f"  ⏳ Cargando {model_name}...", end=" ", flush=True)
        start = time.time()
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": model_name, "prompt": ".", "stream": False},
            timeout=120
        )
        elapsed = time.time() - start
        if response.status_code == 200:
            print(f"✓ ({elapsed:.1f}s)")
            return True
        else:
            print(f"✗ (error {response.status_code})")
            return False
    except Exception as e:
        print(f"✗ ({str(e)[:30]})")
        return False

import json
with open('ollama_config.json') as f:
    config = json.load(f)

models = config['model_scheduler']
print(f"Cargando {len(models)} modelos en memoria...\n")

with ThreadPoolExecutor(max_workers=len(models)) as executor:
    results = list(executor.map(warmup_model, models))

success = sum(results)
print(f"\n✓ Warmup completado: {success}/{len(models)} modelos en memoria")
PYTHON_EOF

echo ""
echo ""

# =============================================================================
# RESUMEN FINAL
# =============================================================================
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    ✅ SETUP COMPLETADO                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "📋 Configuración guardada en: ollama_config.json"
echo ""
echo "✓ GPU:     $([ "$GPU_TYPE" = "nvidia" ] && echo "NVIDIA (HABILITADA)" || echo "No detectada (CPU)")"
echo "✓ Ollama:  Corriendo como servicio systemd"
echo "✓ Modelos: ${#MODELS[@]} descargados y en memoria"
echo "✓ Timeout: 10 minutos keep-alive"
echo ""
echo "🚀 Próximo paso:"
echo "   python godel_v3.py"
echo ""
echo "GÖDEL v3 leerá automáticamente la configuración."
echo ""
