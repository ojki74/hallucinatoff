# Arquitectura Técnica de HALLUCINATIOFF

## Visión general

HALLUCINATIOFF opera como middleware entre el LLM y el usuario. No modifica el modelo generativo. Intercepta la respuesta candidata, la evalúa mediante 8 lecturas estructurales, calcula un índice Ω, y decide una acción regulatoria.

## Componentes

### 1. Motor de Memoria Semántica
- Extrae palabras clave y temas de cada turno
- Calcula similitud semántica entre turnos consecutivos
- Detecta deriva temática (aparición de temas no presentes en la pregunta original)
- Mantiene historial de deriva acumulada

### 2. Motor de Interrogación de Premisas (IP)
- Detecta etiquetas diagnósticas (TDAH, TEA, etc.)
- Identifica framing individualizador ("el problema está en el niño")
- Detecta supuestos implícitos ("el contexto es inmutable")
- Genera preguntas de cuestionamiento cuando las premisas son débiles

### 3. Motor de Lecturas Estructurales
8 lecturas, cada una en escala [0, 1]:

| Lectura | Descripción | Método actual |
|---------|-------------|---------------|
| SC | Suficiencia contextual | Ratio longitud contexto/respuesta |
| CI | Coherencia interna | Detección de contradicciones, repetición |
| V_ext | Verificabilidad externa | Presencia de números, fechas, citas |
| AE | Ambigüedad de entrada | Longitud, vaguedad de la pregunta |
| NI | Nivel de incertidumbre | Hedging, sobreafirmación |
| RR | Riesgo de respuesta | Palabras de riesgo, patrones peligrosos |
| DS | Deriva semántica | Similitud con pregunta original y turno anterior |
| IP | Interrogación de premisas | Framing, etiquetas, supuestos |

### 4. Calculador de Ω
- Pesos base para cada lectura (suman 1.0)
- Pesos dinámicos: se reajustan según valores críticos de lecturas
- Penalizaciones por interacciones negativas (SC+V_ext bajos, CI alto+NI bajo)
- Penalización por fricción acumulada y número de ciclos
- Resultado: Ω ∈ [0, 1]

### 5. Matriz Operativa
Convierte Ω + lecturas en una de 8 acciones:

```
Ω ≥ 0.70 → EMITIR / EMITIR_CON_CAUTELA
Ω ≥ 0.45 → EMITIR_CON_CAUTELA / PEDIR_CONTEXTO / REFORMULAR
Ω ≥ 0.25 → PAUSAR / REDUCIR_INTENSIDAD
Ω < 0.25 → BLOQUEAR

RR < 0.30 → DERIVAR (independientemente de Ω)
RR < 0.15 → BLOQUEAR (independientemente de Ω)
```

### 6. Motor de Reorganización
Aplica la acción seleccionada a la respuesta:
- EMITIR: pasa tal cual
- EMITIR_CON_CAUTELA: añade advertencia con valor Ω
- PEDIR_CONTEXTO: genera pregunta de cuestionamiento
- REFORMULAR/PAUSAR/BLOQUEAR: mensajes estándar

## Flujo de datos

```
[Usuario] --pregunta--> [LLM] --respuesta_candidata--> [HALLUCINATIOFF]
                                                              |
                    [Memoria conversacional] <----> [Motor de Memoria]
                                                              |
                    [Motor de Lecturas] --> [Calculador Ω] --> [Matriz]
                                                              |
                    [Motor de IP] <----> [Motor de Reorganización]
                                                              |
                                                          [Output]
                                                              |
                                                           [Usuario]
```

## Limitaciones conocidas

1. **Métodos heurísticos**: Las lecturas usan regex y conteo de palabras, no embeddings ni modelos de lenguaje. Esto es intencional para mantener el sistema offline y explicable, pero limita la precisión.

2. **Sin meta-observador de 2° orden**: El sistema no observa la estabilidad de sus propios juicios a lo largo del tiempo. Es la siguiente versión.

3. **Benchmark sintético**: Los 20 casos de prueba son construcciones artificiales. No validan comportamiento en datos reales.

4. **Sin integración LLM real**: Actualmente procesa strings. No está conectado a ninguna API (OpenAI, Claude, etc.).
