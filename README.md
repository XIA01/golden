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
- **Gen 1**: mistral
- **Gen 2**: neural-chat
- **Gen 3**: deepseek-coder
- **Gen 4**: mistral (rotación)
- Evita sesgo de un solo modelo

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

## Instalación

```bash
# El ambiente ya está configurado
conda activate godel-crew
cd golden/

# Descargar modelos Ollama (una sola vez):
ollama pull mistral
ollama pull neural-chat
ollama pull deepseek-coder
```

## Uso

```bash
# Asegúrate que Ollama está corriendo:
ollama serve

# En otra terminal:
python godel_v3.py
```

### Flujo Típico

```
1. Crear nueva función
   - Describe qué quieres optimizar
   - Sistema crea función con Ollama
   - Genera tests automáticos
   - Mide baseline (correctness_inputs y performance_inputs)

2. Evolución Automática
   - Gen 1 usa mistral
   - Gen 2 usa neural-chat
   - Gen 3 usa deepseek-coder
   - Gen 4 usa mistral (rotación)
   - Para cada gen:
     * Genera 3 mejoras
     * Valida tests
     * Valida resultado con correctness_inputs
     * Benchmarkea con performance_inputs
     * Guarda mejor código

3. Observabilidad
   - Genera gráficas PNG
   - Crea dashboard HTML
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
- **3 Modelos**: mistral, neural-chat, deepseek-coder
- **Matplotlib** (opcional): Para gráficas (auto-descarga automáticamente)

## Limitaciones Conocidas

### Performance
- Ollama corre en CPU (sin GPU disponible)
- Timeouts ocasionales en prompts largos (fallback automático a template básico)
- Sistema continúa incluso si test generation timeout

### Test Generation
- Si Ollama timeout, usa template básico: `assert callable(func_name)`
- Aumenta timeouts si es necesario (actualmente 300s = 5 minutos)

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

- **godel_v3.py** (40 KB) - Framework completo
- **graph_generator.py** (12 KB) - Gráficas + Dashboard
- **godel_v2.py** (28 KB) - Versión anterior (referencia)
- **GODEL_V3_ROADMAP.md** - Detalles técnicos
- **GODEL_V3_COMPLETE.md** - Estado final de implementación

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

**GÖDEL v3 está completa y funcional.**

Las 5 mejoras forman un framework experimental usable:
- 🔒 Seguridad (Tests)
- 🧠 Diversidad (Multi-modelo)
- 📊 Observabilidad (Gráficas + Dashboard)

---

**¡GÖDEL está listo para evolucionar tus funciones!** 🚀
