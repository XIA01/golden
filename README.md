# 🚀 GÖDEL v5: Autocuración y Refinamiento Recursivo (PARR)

**Framework que optimiza funciones Python automáticamente, se auto-regula mediante convergencia emergente, y se auto-cura cuando genera código fallido.**

## ¿Qué es GÖDEL v5?

GÖDEL es un framework que:
1. **Crea funciones** a partir de descripciones en lenguaje natural
2. **Las optimiza automáticamente** usando 3 modelos IA diferentes
3. **Valida mejoras** contra tests inmutables y reglas de comportamiento emergentes
4. **Se observa a sí mismo** y decide automáticamente cuándo parar de evolucionar
5. **Se auto-cura cuando falla**: El modelo que generó código erróneo debe arreglarlo (accountability)
6. **Aprende de sus errores**: Meta-learning global que mejora con cada project
7. **Genera observabilidad** completa con convergencia, proyecciones y métricas de estabilidad

## 🏥 El Protocolo PARR (v5 - Novedoso)

### 4 Fases de Autocuración por Error

Cuando código generado falla, GÖDEL ejecuta el **Protocolo de Autocuración y Refinamiento Recursivo (PARR)**:

1. **Intento**: Genera código y lo valida (tests, correctness, performance)

2. **Juicio**: Si falla, captura error COMPLETO:
   - Traceback completo (no truncado)
   - Inputs que causaron el error
   - Valores esperados vs reales
   - Categoría automática del error

3. **Diagnóstico**: Consulta meta-aprendizaje:
   - Carga `global_learning.json` con patrones históricos
   - Genera hints adaptativos según categoría de error
   - Prepara prompt Chain-of-Thought para healing

4. **Réplica**: El MISMO modelo que generó el error intenta arreglarlo:
   - Máximo 3 intentos de sanación
   - Detecta loops infinitos por hash de error_signature
   - Valida código curado contra todo el pipeline
   - Registra intento en historial

### Categorías de Error Detectadas

- **type_mismatch**: Firma incompatible → "preserva función signature"
- **precision_error**: Float precision (0.999999 vs 1.0) → "usa math.isclose"
- **recursion_error**: RecursionError → "convierte a iterativo"
- **logic_error**: Resultado incorrecto → "revisa algoritmo"
- **timeout_error**: Infinite loop/timeout → "timeout detection"

### Meta-Learning: `global_learning.json`

Cada proyecto acumula aprendizaje cross-project:
```json
{
  "total_healing_attempts": 42,
  "success_rate": "73.8%",
  "model_performance": {
    "qwen2.5-coder:7b": {
      "success_rate": "68%",
      "common_error_types": {"logic_error": 12, "recursion_error": 5}
    }
  },
  "error_patterns": {
    "recursion_error": {
      "healing_rate": "85%",
      "common_hints": ["convert to iterative", "add base case"]
    }
  }
}
```

## 7 Características Principales

✅ **1. Tests Ley Suprema** (v4)
Tests se generan automáticamente en Gen 0 como contrato inmutable. Todas las mejoras se validan contra estos tests; si una los rompe, se rechaza automáticamente.

✅ **2. Separación Correctness ≠ Performance** (v4)
- **Inputs pequeños**: validar que mejoras dan resultado correcto
- **Inputs grandes**: medir performance real
- Detecta "mejoras falsas" que optimizan para un caso pero rompen otros

✅ **3. Invariantes Emergentes** (v4)
Sistema genera automáticamente 50 inputs exploratorios, ejecuta Gen 0 con ellos, y extrae invariantes de comportamiento (tipo de retorno, determinismo, monotonía, etc.). Rechaza mejoras que violen invariantes hard (>5% violación) y penaliza soft (>20% violación).

✅ **4. Detección de Convergencia** (v4)
Monitorea mejoras recientes: si <1% durante 3+ generaciones consecutivas, pausa automáticamente. Muestra mensaje claro: "🔍 CONVERGENCIA DETECTADA" y continúa esperando instrucciones.

✅ **5. Métricas de Estabilidad** (v4)
Calcula no solo tiempo promedio sino varianza y jitter. Generación 0 es hipótesis inicial; varianza establece baseline de "ruido" del sistema. Detecta si mejoras son reales o ruido.

✅ **6. Multi-Modelo Rotativo** (v4)
- **Gen 1, 4, 7...**: qwen2.5-coder:7b (generador rápido)
- **Gen 2, 5, 8...**: deepseek-coder-v2:16b (el más preciso)
- **Gen 3, 6, 9...**: llama3.2:11b (balance velocidad-calidad)
- Rotación fija evita sesgo de un solo modelo

✅ **7. Autocuración Recursiva (v5 - NUEVO)**
Cuando código falla, el modelo que lo generó lo cura mediante:
- Captura detallada del error con traceback completo
- Chain-of-Thought healing con 3 fases (DIAGNÓSTICO → ESTRATEGIA → CÓDIGO SANADO)
- Hints adaptativos basados en categoría de error
- Retry loop con detección de infinite loop
- Meta-learning acumulativo en `global_learning.json`

## Dashboard con Observación (v4)

Genera `dashboard.html` con:
- **Stats**: Baseline, Mejor Tiempo, Mejora %, Generaciones
- **Observación**: Tendencia (Mejorando/Estancada/Convergiendo), Proyección (+3 gens), Estabilidad
- **Gráficas**: Tiempo vs Gen, Mejora Acumulada %, Tendencia + Proyección
- **Tabla**: Historial con estrategias y modelos usados
- Auto-abre en navegador. Diseño responsivo, sin dependencias externas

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
python godel.py

# El sistema lee automáticamente ollama_config.json
```

### Flujo Típico

```
1. Crear nueva función
   - Describe qué quieres: "suma los primeros N primos"
   - Sistema crea función y genera 50 inputs exploratorios
   - Extrae invariantes emergentes del comportamiento inicial
   - Genera tests automáticos en Gen 0 (INMUTABLES)
   - Mide baseline con correctness_inputs (pequeños) y performance_inputs (grandes)

2. Evolución Auto-Observada (hasta convergencia)
   - Gen 1: qwen2.5-coder:7b genera 3 mejoras
   - Gen 2: deepseek-coder-v2:16b genera 3 mejoras
   - Gen 3: llama3.2:11b genera 3 mejoras
   - Gen 4+: rotación continúa...

   Para cada mejora:
     • Valida que PASE los tests (contrato inmutable)
     • Valida que respete invariantes emergentes
     • Valida resultado con correctness_inputs (pequeños)
     • Si pasa, benchmarkea con performance_inputs (grandes)
     • Guarda mejor código si es más rápido

   Sistema se auto-observa:
     • Monitorea % mejora en últimas 3 generaciones
     • Si mejora < 1%, incrementa contador de estancamiento
     • Cuando estancamiento >= 3 gens → PAUSA AUTOMÁTICA

3. Observabilidad Inteligente
   - Genera gráficas PNG:
     • Tiempo vs Generación (con baseline y varianza)
     • Mejora Acumulada %
     • Tendencia + Proyección (+3 gens)
   - Crea dashboard.html con:
     • Estadísticas y tendencia actual
     • Proyección de mejora futura
     • Métrica de estabilidad del sistema
   - Auto-abre en navegador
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
├── invariants.py                ← Invariantes emergentes minadas
├── benchmark.json               ← Métricas, convergencia, modelos usados
├── dashboard.html               ← Se abre en navegador
├── README.md                    ← Info auto-generada
├── graphs/
│   ├── time_vs_generation.png
│   ├── improvement_accumulated.png
│   └── trend_projection.png     ← Tendencia + Proyección
├── history/
│   ├── gen_00_original.py
│   ├── gen_01_strategy1.py
│   ├── gen_02_strategy2.py
│   └── ...
└── exploratory_data.json        ← Pares (input, output) para invariantes
```

## Características Reales

✅ **Auto-Regulación**: El sistema decide cuándo parar basado en convergencia emergente
✅ **Persistencia**: Proyectos en `projects/`, recuperable automáticamente
✅ **Validación multinivel**: Tests + Invariantes + Correctness + Performance
✅ **Invariantes Emergentes**: Sistema descubre reglas de comportamiento automáticamente
✅ **Multi-modelo**: 3 modelos rotan por generación (sin sesgo)
✅ **Benchmarking justo**: Correctness con inputs pequeños, Performance con grandes
✅ **Métricas de Confianza**: Varianza, jitter y estabilidad del sistema
✅ **Observabilidad completa**: Gráficas + Proyecciones + Dashboard HTML
✅ **Graceful degradation**: Continúa aunque Ollama timeout
✅ **GPU-Ready**: 15-25x más rápido con NVIDIA RTX (Ollama auto-detecta)
✅ **Historial completo**: Todas las versiones en `history/`
✅ **Backward compatible**: Proyectos v3 se auto-convierten a v4

## Requisitos

- **Ollama 0.1.27+**: Servidor LLM en `localhost:11434` (auto-detecta GPU)
- **Python 3.11+**: Con conda/mamba
- **GPU (Recomendada)**: NVIDIA RTX 3060+ → 60 tok/s (15-25x vs CPU)
  - CPU fallback: 4 tok/s (lento pero funcional)
  - Ollama auto-detecta CUDA y usa GPU automáticamente
- **3 Modelos**: Descargados automáticamente por setup_godel.sh
  - qwen2.5-coder:7b (4.7GB)
  - deepseek-coder-v2:16b (8.9GB)
  - llama3.2:11b (4.1GB)
  - Total: ~18GB (caben en VRAM de RTX 3060 de 12GB)
- **Matplotlib**: Para gráficas (instalado automáticamente)
- **NumPy**: Para trend projection (instalado automáticamente)

## Limitaciones Conocidas

### Performance (Mejorado en v4)
- **Con GPU NVIDIA**: 60 tok/s → Gen completa en ~5-10 minutos
- **En CPU**: 4 tok/s → Gen en ~60-120 minutos (slowdown 15x)
- Sistema tiene timeouts generosos: 120s para tests, 180s para mejoras
- GPU auto-detectada: Ollama 0.1.27+ detecta CUDA sin configuración

### Convergencia
- Convergencia detectada cuando mejora < 1% durante 3+ gens
- Pausa automática, pero se puede continuar manualmente
- No siempre significa óptimo global (puede haber plateaus locales)

### Invariantes Emergentes
- Si Ollama timeout en gen de inputs, usa template básico
- Invariantes se extraen solo de Gen 0, no se re-entrena
- Hard invariants rechazan si >5% violación; soft si >20%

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

- **godel.py** - Framework v4 completo:
  - Generación de funciones y tests (Gen 0)
  - Mining de invariantes emergentes (50 inputs exploratorios)
  - Evolución con validación multinivel
  - Detección automática de convergencia
  - Cálculo de varianza y estabilidad
- **graph_generator.py** - Observabilidad v4:
  - Gráficas: tiempo vs gen, mejora acumulada, trend + proyección
  - Dashboard HTML con stats, observación, tendencia
  - Cálculo de proyección (+3 generaciones)
- **setup_godel.sh** - Setup unificado (GPU detection, Ollama, modelos)
- **ollama_config.json** - Config centralizada (modelos, GPU, URLs)
- **projects/** - Proyectos con estructura v4:
  - `current_best.py` - mejor código encontrado
  - `tests.py` - tests inmutables (Gen 0)
  - `invariants.py` - invariantes emergentes
  - `benchmark.json` - métricas y convergencia
  - `exploratory_data.json` - datos para mining
  - `graphs/` - PNG con observaciones
  - `history/` - historial completo

## Cambios en v4

✅ **Auto-Observación**: Sistema decide por sí solo cuándo parar (convergencia emergente)
✅ **Invariantes Emergentes**: Mining automático de 50 inputs → extrae reglas de comportamiento
✅ **Métricas de Confianza**: Varianza y jitter para detectar si mejoras son reales o ruido
✅ **Trend Projection**: Predice mejora en próximas 3 generaciones basado en tendencia actual
✅ **GPU Support**: Ollama auto-detecta CUDA, 15-25x speedup vs CPU
✅ **Convergencia Automática**: Si mejora < 1% por 3 gens → PAUSA (puede continuar manualmente)
✅ **Dashboard Observador**: Muestra tendencia, proyección, estabilidad, no solo métricas crudas

## Ejemplo Rápido

```
Describe la función: suma de dos números
Nombre del proyecto: suma_simple_v1
Valor pequeño (correctness): 3
Valor grande (performance): 1000

→ Sistema genera función + 50 inputs exploratorios
→ Extrae invariantes emergentes
→ Crea tests en Gen 0 (INMUTABLES)
→ Mide baseline
→ Gen 1 (qwen) optimiza
→ Gen 2 (deepseek) optimiza
→ Gen 3 (llama) optimiza
→ Sistema detecta convergencia
→ 🔍 CONVERGENCIA DETECTADA (mejora < 1% × 3 gens)
→ Genera gráficas + dashboard
→ Auto-abre en navegador
```

## Garantías de v4

| Aspecto | Garantía |
|---------|----------|
| **Correctitud** | Tests + Invariantes = contrato inmutable, mejoras que lo rompen se rechazan |
| **Confianza** | Varianza y estabilidad métricas, detecta si mejoras son reales o ruido |
| **Fairness** | Correctness (inputs pequeños) ≠ Performance (inputs grandes) |
| **Diversidad** | 3 modelos rotan automáticamente, evita sesgo |
| **Auto-Regulación** | Sistema detecta convergencia y decide automáticamente cuándo parar |
| **Observabilidad** | Gráficas + Proyecciones + Dashboard con tendencia y estabilidad |
| **Robustez** | Continúa aunque componentes fallen (graceful degradation) |

## Estado

**GÖDEL v4 ESTÁ COMPLETA Y FUNCIONAL** ✅

### Las 7 Características Implementadas

| Característica | Estado | Descripción |
|---|---|---|
| **1. Tests Ley Suprema** | ✅ | Tests Gen 0, inmutables, validan todas mejoras |
| **2. Correctness ≠ Performance** | ✅ | Inputs pequeños validan, grandes benmarquean |
| **3. Invariantes Emergentes** | ✅ | Mining automático, validación hard/soft |
| **4. Convergencia Auto-Detectada** | ✅ | Si mejora <1% × 3 gens → pausa automática |
| **5. Métricas de Estabilidad** | ✅ | Varianza, jitter, detección de ruido |
| **6. Multi-Modelo Rotativo** | ✅ | qwen → deepseek → llama (sin sesgo) |
| **7. Dashboard Observable** | ✅ | Tendencia, Proyección, Estabilidad, Gráficas |

### Mejoras desde v3

✅ **Invariantes Emergentes**: Sistema descubre reglas de comportamiento automáticamente
✅ **Auto-Regulación**: Detecta convergencia y decide cuándo parar
✅ **Métricas de Confianza**: No solo promedio, sino varianza y estabilidad
✅ **Proyecciones**: Predice mejora en próximas generaciones
✅ **GPU Support**: 15-25x speedup con NVIDIA RTX (auto-detectado)

### Próximos Pasos (v4.1+)

- [ ] Múltiples parámetros y tipos de retorno complejos
- [ ] Estrategias de evolución adaptativas (no solo rotación fija)
- [ ] Meta-optimización de prompts basada en historial
- [ ] Distributed computing para exploración paralela

---

## Quick Start

```bash
# 1. Setup unificado (hace TODO: GPU detection, Ollama, modelos)
bash setup_godel.sh

# 2. Ejecutar
python godel.py

# 3. Crear proyecto:
#    - Describe función
#    - Sistema genera invariantes
#    - Define generaciones a ejecutar
#    - Sistema se auto-observa y detiene en convergencia
```

---

**¡GÖDEL v4 está listo para optimizar y auto-regular sus evoluciones!** 🚀
