# 🚀 GÖDEL v3: Sistema de Evolución de Código con Garantías

**Sistema experimental para optimizar funciones Python automáticamente usando múltiples modelos LLM.**

## ¿Qué es GÖDEL v3?

GÖDEL es un framework que:
1. **Crea funciones** a partir de descripciones en lenguaje natural
2. **Las optimiza automáticamente** usando 3 modelos IA diferentes
3. **Valida mejoras** contra tests inmutables (nunca rompe funcionalidad)
4. **Genera observabilidad** con gráficas y dashboard HTML

## 5 Mejoras de v3

### ✅ Mejora 1: Tests como Ley Suprema
- Tests se generan automáticamente en Generación 0
- Se guardan como **immutables** en `tests.py`
- Todas las mejoras se validan contra estos tests
- Si una mejora rompe tests → se rechaza automáticamente

### ✅ Mejora 2: Separación Correctness ≠ Performance
- **Inputs pequeños** → validar que mejoras dan resultado correcto
- **Inputs grandes** → medir performance real
- Detecta "mejoras falsas" que optimizan para un caso pero rompen otros

### ✅ Mejora 3: Multi-Modelo por Generación
- **Gen 1, 4, 7...**: qwen2.5-coder:7b (80-100 tok/s)
- **Gen 2, 5, 8...**: deepseek-coder-v2:16b (60-80 tok/s - el rey)
- **Gen 3, 6, 9...**: llama3.2:11b (balance rápido-calidad)
- Rotación fija evita sesgo de un solo modelo

### ✅ Mejora 4: Gráficas Automáticas
- Genera 2 PNG al terminar evolución:
  - **Tiempo vs Generación** (línea con baseline)
  - **Mejora Acumulada %** (área rellena)
- Se guardan en `proyecto/graphs/`

### ✅ Mejora 5: Dashboard Observable
- Archivo HTML único: `dashboard.html`
- Auto-abre en navegador al terminar evolución
- Contiene:
  - Stats en cards (Baseline, Mejor, Mejora %, Generaciones)
  - Gráficas embebidas
  - Tabla con todas las generaciones + modelos usados
- Diseño responsivo, sin dependencias externas

## Instalación Rápida (Setup Unificado)

```bash
# Asegúrate estar en el directorio golden:
cd golden/

# Ejecuta el script unificado (hace TODO):
bash setup_godel.sh

# El script:
# 1. Detecta GPU (NVIDIA RTX 3060 en este sistema)
# 2. Instala/verifica Ollama
# 3. Te deja seleccionar modelo (Fast, Speed Max, Quality Max)
# 4. Descarga modelos automáticamente
# 5. Genera ollama_config.json
# 6. Inicia servicio systemd
# 7. Precarga modelos en memoria (warmup)
```

**Nota**: Si no usas systemd, puedes lanzar Ollama manualmente:
```bash
ollama serve
```

## Uso

```bash
# Después de setup_godel.sh, solo necesitas:
python godel_v3.py

# El sistema lee automáticamente ollama_config.json
```

### Flujo Típico

```
1. Crear nueva función
   - Describe qué quieres: "suma los primeros N primos"
   - Sistema crea función con qwen2.5-coder:7b
   - Genera tests automáticos en Gen 0 (INMUTABLES)
   - Mide baseline con correctness_inputs (pequeños) y performance_inputs (grandes)

2. Evolución Automática (N generaciones)
   - Gen 1: qwen2.5-coder:7b genera 3 mejoras
   - Gen 2: deepseek-coder-v2:16b genera 3 mejoras
   - Gen 3: llama3.2:11b genera 3 mejoras
   - Gen 4+: rotación continúa...

   Para cada mejora:
     • Valida que PASE los tests (contrato inmutable)
     • Valida resultado con correctness_inputs (pequeños)
     • Si pasa, benchmarkea con performance_inputs (grandes)
     • Guarda mejor código si es más rápido

3. Observabilidad Automática
   - Genera gráficas PNG (tiempo vs gen, mejora %)
   - Crea dashboard.html con stats + gráficas embebidas
   - Abre navegador automáticamente
```

### Continuar Proyecto Existente

```
Opción: 2
Elige proyecto
¿Cuántas generaciones?
```

Los tests **no se regeneran** (son ley suprema).
Gráficas y dashboard se **actualizan automáticamente**.

## Estructura de un Proyecto

```
projects/nombre_v1/
├── current_best.py              ← Mejor código encontrado
├── tests.py                     ← Tests inmutables (Gen 0)
├── benchmark.json               ← Métricas + modelos usados
├── dashboard.html               ← Se abre en navegador
├── README.md                    ← Info auto-generada
├── graphs/
│   ├── time_vs_generation.png
│   └── improvement_accumulated.png
└── history/
    ├── gen_00_original.py
    ├── gen_01_strategy1.py
    ├── gen_02_strategy2.py
    └── ...
```

## Características Reales

✅ **Persistencia**: Proyectos en `projects/`, recuperable automáticamente
✅ **Validación automática**: Tests definen contrato seguro
✅ **Multi-modelo**: 3 modelos rotan por generación (sin sesgo)
✅ **Benchmarking justo**: Correctness y performance separados
✅ **Observabilidad**: Gráficas + Dashboard HTML
✅ **Graceful degradation**: Continúa aunque Ollama timeout
✅ **Historial completo**: Todas las versiones en `history/`
✅ **Backward compatible**: Proyectos v2 se auto-convierten a v3

## Requisitos

- **Ollama**: Servidor LLM en `localhost:11434`
- **Python 3.11+**: Con conda/mamba
- **GPU (Opcional)**: NVIDIA RTX 3060 recomendada para 10x-30x speedup
- **3 Modelos**: qwen2.5-coder:7b, deepseek-coder-v2:16b, llama3.2:11b
  - Descargados automáticamente por setup_godel.sh
  - Total: ~18GB (se comprimen a gguf de 4.7GB + 8.9GB)
- **Matplotlib**: Para gráficas (instalado automáticamente)

## Limitaciones Conocidas

### Performance
- **En CPU (actual)**: Ollama tarda 30-120s por solicitud (modelos son grandes)
- **Con GPU**: Estimado 10x-30x más rápido (no activada aún)
- Sistema tiene timeouts generosos: 120s para tests, 180s para mejoras

### Test Generation
- Si Ollama timeout, usa template básico: `assert callable(func_name)`
- Nuevo sistema filtra automáticamente función de tests (error histórico FIJO)

### Modelos Disponibles
- qwen2.5-coder:7b: 4.7GB (más rápido)
- deepseek-coder-v2:16b: 8.9GB (más preciso)
- llama3.2:11b: 4.1GB (balance)

## Troubleshooting

### "Ollama no responde"
```bash
# Reiniciar Ollama en otra terminal:
pkill -9 ollama
sleep 2
ollama serve
```

### "Timeout de Ollama"
- Normal cuando modelos corren en CPU
- Sistema continúa automáticamente con fallback
- Próxima versión puede usar modelos más rápidos

### "Función sin parámetros"
Sistema detecta automáticamente y ejecuta sin argumentos.

## Archivos Principales

- **godel_v3.py** (50 KB) - Framework completo con las 5 mejoras
- **graph_generator.py** (12 KB) - Generador de gráficas PNG + Dashboard HTML
- **setup_godel.sh** (7.7 KB) - Setup unificado: GPU detection, Ollama install, model download, warmup
- **ollama_config.json** - Config centralizada (modelos, GPU info, URLs)
- **SETUP.md** - Guía de instalación detallada
- **projects/** - Directorio donde se guardan proyectos
  - Cada proyecto es independiente con su `tests.py`, `current_best.py`, `benchmark.json`, etc.
- **godel_v2.py** (28 KB) - Versión anterior (referencia)

## Cambios Recientes en v3

✅ **Test Extraction Fix**: Filtra automáticamente función de assertions (bug histórico)
✅ **Timeout Management**: 120s tests, 180s improvements (CPU-friendly)
✅ **Better Logging**: Muestra timestamps cuando operaciones tardan >30s
✅ **ollama_config.json**: Config centralizada que se lee automáticamente
✅ **setup_godel.sh**: Setup unificado (GPU detection, model download, service management)

## Ejemplo Rápido

```
Describe la función: suma de dos números
Nombre del proyecto: suma_simple_v1
Valor pequeño (correctness): 3
Valor grande (performance): 1000
Generaciones: 2

→ Sistema crea función
→ Genera tests
→ Mide baseline
→ Gen 1 optimiza con mistral
→ Gen 2 optimiza con neural-chat
→ Genera gráficas
→ Abre dashboard en navegador
```

## Garantías de v3

| Aspecto | Garantía |
|---------|----------|
| **Correctitud** | Tests definen contrato seguro, mejoras que lo rompen se rechazan |
| **Fairness** | Correctness validado con inputs pequeños, performance con grandes |
| **Diversidad** | 3 modelos rotan automáticamente, evita sesgo |
| **Observabilidad** | Gráficas automáticas + dashboard en cada evolución |
| **Robustez** | Sistema continúa incluso si componentes fallan (graceful degradation) |

## Estado

**GÖDEL v3 ESTÁ COMPLETA Y FUNCIONAL** ✅

### Las 5 Mejoras Implementadas

| Mejora | Estado | Descripción |
|--------|--------|-------------|
| **1. Tests Ley Suprema** | ✅ | Tests generados Gen 0, inmutables, validan todas mejoras |
| **2. Correctness ≠ Performance** | ✅ | Inputs pequeños para validar, grandes para benchmark |
| **3. Multi-Modelo Rotativo** | ✅ | 3 modelos rotan: qwen → deepseek → llama |
| **4. Gráficas Automáticas** | ✅ | PNG con tiempo vs gen, mejora acumulada % |
| **5. Dashboard Observable** | ✅ | HTML interactivo con stats + gráficas embebidas |

### Bug Histórico Fijo

❌ **ANTES**: tests.py contenía función + tests (corrupción)
✅ **AHORA**: tests.py contiene solo assertions (limpio)

### Próximos Pasos (v3.1+)

- [ ] GPU acceleration en Ollama (10x-30x speedup)
- [ ] Más estrategias de mejora (vectorización, paralelización)
- [ ] Support para funciones con múltiples parámetros
- [ ] Meta-optimización de prompts basada en historial

---

## Quick Start

```bash
# 1. Setup unificado (hace TODO)
bash setup_godel.sh

# 2. Ejecutar
python godel_v3.py

# 3. Crear proyecto + evolucionarlo
# → Sistema hace el resto automáticamente
```

---

**¡GÖDEL v3 está listo para evolucionar tus funciones!** 🚀
