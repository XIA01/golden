# 🚀 GÖDEL v2: Sistema de Evolución Infinita de Código

**Optimiza funciones Python automáticamente con IA.**

## ¿Qué es GÖDEL?

GÖDEL es un sistema que:
1. **Crea funciones** a partir de descripciones en lenguaje natural (usando Ollama)
2. **Las optimiza infinitamente** generando múltiples estrategias de mejora
3. **Guarda todo automáticamente** en proyectos persistentes
4. **Muestra resultados en vivo** con colores y código ganador

## Características

✅ **Persistencia**: Los proyectos viven en `projects/` y se recuperan automáticamente
✅ **Evolución acumulativa**: Cada generación optimiza la mejor anterior, no la original
✅ **Interfaz colorida**: Terminal profesional con colores ANSI
✅ **Smart inference**: Detecta automáticamente argumentos de función
✅ **Historial completo**: Todas las versiones guardadas en `history/`
✅ **Benchmarking**: Métricas de rendimiento en `benchmark.json`

## Instalación

```bash
# El ambiente ya está configurado
conda activate godel-crew
cd golden/

# Verificar setup (opcional)
python test_setup.py
```

## Uso

```bash
python godel_v2.py
```

### Menú Principal

```
OPCIONES:
  1. Crear nueva función
  2. Continuar optimizando proyecto existente
  3. Salir
```

### Ejemplo: Crear y Optimizar

```
Opción: 1
Describe: "Suma de números pares hasta N"
Nombre del proyecto: suma_pares_v1
Valor de prueba: 20
¿Cuántas generaciones?: 2
```

El sistema:
- Crea la función con IA
- La benchmarkea (baseline)
- Genera 2 generaciones de mejoras
- Muestra el código ganador
- Guarda todo en `projects/suma_pares_v1/`

### Ejemplo: Continuar Proyecto

```
Opción: 2
Elige proyecto: 1
¿Cuántas generaciones?: 3
```

Automáticamente:
- Carga el mejor código anterior
- Genera 3 generaciones de mejoras
- Las mejoras se acumulan (GEN 3 optimiza GEN 2)
- Actualiza el benchmark

## Estructura de un Proyecto

```
projects/suma_pares_v1/
├── current_best.py          ← Mejor versión actual
├── benchmark.json           ← Métricas de rendimiento
├── README.md                ← Info auto-generada
└── history/
    ├── gen_00_original.py
    ├── gen_01_memoized.py
    ├── gen_02_formula.py
    └── ...
```

## Archivos

### 🎯 Principales
- **godel_v2.py** - Sistema principal (ejecuta este)
- **environment.yml** - Dependencias conda
- **setup_ollama.sh** - Script de setup (opcional)

### 📚 Documentación
- **GODEL_V2_CHANGELOG.md** - Cambios y mejoras implementadas
- **README.md** - Este archivo

### 🔧 Utilidades
- **test_setup.py** - Verifica que todo esté configurado

## Requisitos

- **Ollama**: Servidor LLM corriendo en `localhost:11434`
- **Python 3.11+**: Con conda/mamba
- **Mistral 7B**: Modelo descargado en Ollama

## Errores Comunes

### "Ollama no está corriendo"
```bash
# En otra terminal:
ollama serve

# O verificar:
curl http://localhost:11434/api/tags
```

### "Timeout de Ollama"
Normal cuando Ollama está procesando. Reintenta automáticamente.

### "Función sin parámetros"
El sistema detecta automáticamente funciones sin argumentos.

## Próximos Pasos

1. Ejecuta: `python godel_v2.py`
2. Opción 1: Crea tu primer función
3. Describe qué quieres optimizar
4. El sistema hace el resto 🚀

## Demo Rápida

Ejemplos de funciones que puedes pedir:
- "Suma de números pares hasta N"
- "Función Fibonacci"
- "Encontrar números primos"
- "Ordenar una lista eficientemente"
- "Calcular factorial"

---

**¡GÖDEL está listo! Que disfrutes optimizando funciones infinitamente.** ✨
