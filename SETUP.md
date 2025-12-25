# 🚀 GÖDEL v3: Setup Unificado

## Instalación Rápida (Una sola vez)

```bash
# 1. Corre el setup unificado
./setup_godel.sh

# Eso es todo. El script:
# ✓ Detecta GPU (NVIDIA)
# ✓ Instala/verifica Ollama
# ✓ Descarga modelos
# ✓ Genera ollama_config.json
# ✓ Hace warmup (carga modelos en memoria)
```

## ¿Qué hace `setup_godel.sh`?

### Paso 1: Detecta GPU
```
✓ GPU NVIDIA detectada: RTX 3060 (12288 MiB)
```
Si no tienes GPU, avisa pero continúa en CPU.

### Paso 2: Verifica Ollama
- Si no está instalado → lo instala automáticamente
- Si existe → verifica que esté corriendo
- Corre como servicio systemd (inicia automáticamente)

### Paso 3: Selecciona modelos

**Opción 1 (RECOMENDADO - Rápido)**
```
qwen2.5-coder:7b       (80-100 tok/s, 4.7 GB)
deepseek-coder-v2:16b  (60-80 tok/s, 8.9 GB)
llama3.2:11b           (balance, 4.1 GB)
```

**Opción 2 (Velocidad máxima)**
```
qwen2.5-coder:7b       (ultra rápido)
neural-chat:7b         (ligero)
```

**Opción 3 (Calidad máxima)**
```
deepseek-coder-v2:16b  (mejor generación)
mistral:7b             (bueno y rápido)
```

### Paso 4: Descarga modelos
- Se descargan en paralelo
- Se guardan en `~/.ollama/models/`

### Paso 5: Genera `ollama_config.json`
```json
{
  "gpu_enabled": true,
  "gpu_type": "nvidia",
  "gpu_info": "NVIDIA GeForce RTX 3060",
  "ollama_url": "http://localhost:11434",
  "ollama_keep_alive": "10m",
  "model_scheduler": [
    "qwen2.5-coder:7b",
    "deepseek-coder-v2:16b",
    "llama3.2:11b"
  ],
  "available_models": [...]
}
```

### Paso 6: Inicia servicio Ollama
- Systemd lo mantiene corriendo
- Se reinicia automáticamente si cae

### Paso 7: Warmup
- Carga todos los modelos en memoria
- 10 minutos keep-alive
- Próximas llamadas son instantáneas (~2-5 seg)

## Cómo usa GÖDEL v3 la configuración

Cuando corres `python godel_v3.py`:
1. Carga `ollama_config.json` automáticamente
2. Usa `model_scheduler` de la config
3. Gen 1 → qwen, Gen 2 → deepseek, Gen 3 → llama, etc.
4. Fallback inteligente si falta modelo
5. Respeta `ollama_keep_alive: 10m`

## Cambiar configuración después

Si quieres cambiar modelos **después** del setup:

```bash
# Editar ollama_config.json
nano ollama_config.json

# Cambiar "model_scheduler"
# GÖDEL v3 lo leerá automáticamente en próxima ejecución
```

O vuelve a correr:
```bash
./setup_godel.sh  # Elige otra opción (1-3)
```

## Verificación de Setup

```bash
# Ver config actual
cat ollama_config.json

# Ver modelos descargados
ollama list

# Ver estado del servicio Ollama
systemctl status ollama

# Ver GPU (si tienes NVIDIA)
nvidia-smi
```

## Troubleshooting

### "Ollama no responde"
```bash
# Reiniciar servicio
sudo systemctl restart ollama
sleep 3
```

### "Modelos no se descargaron"
```bash
# Verificar descarga manual
ollama pull qwen2.5-coder:7b
```

### "¿Dónde están los modelos?"
```bash
ls ~/.ollama/models/blobs/
```

### "¿Cómo cambio GPU?"
```bash
# No necesitas hacer nada - Ollama detecta automáticamente
# Si quieres forzar CPU:
# En ollama_config.json: "gpu_enabled": false
```

## Próximos pasos

```bash
python godel_v3.py
```

¡GÖDEL v3 está listo! 🚀

---

**Nota**: Este setup es una sola vez. Después, GÖDEL v3 se mantiene solo con `ollama_config.json`.
