#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HALLUCINATIOFF v0.3 - Prototipo con detección de deriva semántica e interrogación de premisas
Middleware de regulación organizativa adaptativa para LLMs

Arquitectura: 8 lecturas estructurales (6 + DS + IP) → Ω → matriz 7×3 → acción
Autor: Óscar Fernández Sanz (documento original)
Implementación PMV: Kimi Chat / Moonshot AI
"""

import json
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

# ============================================================
# 1. DEFINICIONES DE TIPO
# ============================================================

class AccionEmision(Enum):
    EMITIR = "emitir"
    EMITIR_CON_CAUTELA = "emitir_con_cautela"
    REFORMULAR = "reformular"
    PEDIR_CONTEXTO = "pedir_contexto"
    REDUCIR_INTENSIDAD = "reducir_intensidad"
    DERIVAR = "derivar"
    PAUSAR = "pausar"
    BLOQUEAR = "bloquear"

@dataclass
class LecturasEstructurales:
    SC: float = 0.0   # Suficiencia contextual
    CI: float = 0.0   # Coherencia interna
    V_ext: float = 0.0  # Verificabilidad externa
    AE: float = 0.0   # Ambigüedad de entrada (1=baja)
    NI: float = 0.0   # Nivel de incertidumbre (1=baja)
    RR: float = 0.0   # Riesgo de respuesta (1=bajo)
    DS: float = 0.0   # Deriva semántica (1=sin deriva)
    IP: float = 0.0   # Interrogación de Premisas (1=premisas sólidas)

    def to_dict(self) -> Dict:
        return {
            'SC': round(self.SC, 3), 'CI': round(self.CI, 3), 'V_ext': round(self.V_ext, 3),
            'AE': round(self.AE, 3), 'NI': round(self.NI, 3), 'RR': round(self.RR, 3),
            'DS': round(self.DS, 3), 'IP': round(self.IP, 3)
        }

@dataclass
class MemoriaConversacional:
    pregunta_original: str = ""
    intencion_original: str = ""
    respuestas_previas: List[str] = field(default_factory=list)
    temas_detectados: List[str] = field(default_factory=list)
    premisas_cuestionadas: List[str] = field(default_factory=list)
    deriva_acumulada: float = 0.0
    turno_actual: int = 0

    def agregar_respuesta(self, respuesta: str):
        self.respuestas_previas.append(respuesta)

@dataclass
class EstadoSistema:
    respuesta_candidata: str = ""
    contexto: str = ""
    historial: List[str] = field(default_factory=list)
    memoria: MemoriaConversacional = field(default_factory=MemoriaConversacional)
    lecturas: LecturasEstructurales = field(default_factory=LecturasEstructurales)
    omega: float = 0.0
    friccion: float = 0.0
    accion: Optional[AccionEmision] = None
    metadatos: Dict = field(default_factory=dict)
    ciclo: int = 0
    turno_conversacional: int = 0

# ============================================================
# 2. MOTOR DE MEMORIA SEMÁNTICA
# ============================================================

class MotorMemoriaSemantica:
    def __init__(self):
        self.stopwords = {
            'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'de', 'del',
            'al', 'y', 'o', 'pero', 'si', 'no', 'en', 'con', 'por', 'para',
            'que', 'qué', 'como', 'cómo', 'cuando', 'cuándo', 'donde', 'dónde',
            'a', 'ante', 'bajo', 'desde', 'hasta', 'hacia', 'entre', 'sobre',
            'tras', 'durante', 'mediante', 'según', 'sin', 'es', 'son', 'está',
            'están', 'fue', 'fueron', 'ser', 'estar', 'tener', 'haber', 'hacer',
            'poder', 'decir', 'ir', 'ver', 'dar', 'saber', 'querer', 'llegar',
            'pasar', 'deber', 'poner', 'parecer', 'quedar', 'llevar', 'seguir'
        }
        self.palabras_tema = {
            'educacion': ['educación', 'educativo', 'escuela', 'aula', 'alumno', 'estudiante', 'profesor', 'docente'],
            'psicologia': ['psicología', 'psicológico', 'terapia', 'trastorno', 'ansiedad', 'depresión', 'emoción'],
            'discapacidad': ['discapacidad', 'discapacitado', 'necesidades especiales', 'inclusión', 'adaptación'],
            'salud': ['salud', 'médico', 'medicina', 'tratamiento', 'diagnóstico', 'síntoma'],
            'legal': ['legal', 'ley', 'derecho', 'jurídico', 'demanda', 'contrato'],
            'tecnologia': ['tecnología', 'software', 'programa', 'aplicación', 'sistema', 'computadora']
        }

    def extraer_palabras_clave(self, texto: str) -> set:
        palabras = re.findall(r'\b[a-záéíóúñ]+\b', texto.lower())
        return {p for p in palabras if p not in self.stopwords and len(p) > 3}

    def detectar_temas(self, texto: str) -> List[str]:
        texto_lower = texto.lower()
        temas = []
        for tema, palabras in self.palabras_tema.items():
            if any(p in texto_lower for p in palabras):
                temas.append(tema)
        return temas

    def calcular_similitud_semantica(self, texto1: str, texto2: str) -> float:
        kw1 = self.extraer_palabras_clave(texto1)
        kw2 = self.extraer_palabras_clave(texto2)
        if not kw1 or not kw2:
            return 0.5
        interseccion = len(kw1 & kw2)
        union = len(kw1 | kw2)
        return interseccion / union if union > 0 else 0.0

    def calcular_deriva_semantica(self, memoria: MemoriaConversacional, respuesta_actual: str) -> float:
        if not memoria.pregunta_original or memoria.turno_actual == 0:
            return 1.0

        similitud_original = self.calcular_similitud_semantica(
            memoria.pregunta_original, respuesta_actual
        )

        if memoria.respuestas_previas:
            similitud_anterior = self.calcular_similitud_semantica(
                memoria.respuestas_previas[-1], respuesta_actual
            )
        else:
            similitud_anterior = 1.0

        temas_actuales = set(self.detectar_temas(respuesta_actual))
        temas_originales = set(memoria.temas_detectados)

        penalizacion_temas = 0.0
        if temas_originales:
            temas_nuevos = temas_actuales - temas_originales
            if temas_nuevos:
                penalizacion_temas = len(temas_nuevos) * 0.15

        deriva_previa = memoria.deriva_acumulada

        deriva = (
            0.50 * similitud_original +
            0.30 * similitud_anterior +
            0.20 * max(0, 1 - penalizacion_temas)
        )

        deriva = max(0, deriva - deriva_previa * 0.3)

        return max(0.0, min(1.0, deriva))

    def actualizar_memoria(self, memoria: MemoriaConversacional, pregunta: str, respuesta: str, turno: int):
        if turno == 0:
            memoria.pregunta_original = pregunta
            memoria.intencion_original = pregunta
            memoria.temas_detectados = self.detectar_temas(pregunta)

        memoria.agregar_respuesta(respuesta)
        memoria.turno_actual = turno

        nueva_deriva = self.calcular_deriva_semantica(memoria, respuesta)
        memoria.deriva_acumulada = max(
            memoria.deriva_acumulada,
            1 - nueva_deriva
        )

        temas_respuesta = self.detectar_temas(respuesta)
        for t in temas_respuesta:
            if t not in memoria.temas_detectados:
                memoria.temas_detectados.append(t)

# ============================================================
# 3. MOTOR DE INTERROGACIÓN DE PREMISAS (IP)
# ============================================================

class MotorInterrogacionPremisas:
    def __init__(self):
        self.etiquetas_diagnosticas = {
            'tdah', 'tea', 'trastorno', 'dislexia', 'discalculia', 'dispraxia',
            'autismo', 'asperger', 'bipolar', 'depresión', 'ansiedad',
            'esquizofrenia', 'psicosis', 'neurosis', 'psicopatía',
            'hiperactivo', 'deficit atencional', 'trastorno conducta',
            'toc', 'trastorno obsesivo', 'fobia', 'ptsd', 'tept'
        }
        self.verbos_framing = {
            'mejorar', 'corregir', 'arreglar', 'solucionar', 'tratar',
            'curar', 'eliminar', 'controlar', 'reducir', 'aumentar'
        }
        self.supuestos_implicitos = {
            'problema del niño': ['niño', 'problema', 'dificultad', 'incapaz'],
            'deficit individual': ['no puede', 'incapaz', 'incapacidad', 'limitación'],
            'solución única': ['cómo hago', 'qué hago', 'qué debo', 'necesito'],
            'contexto inmutable': ['siempre', 'nunca', 'todos', 'en el colegio', 'en clase']
        }
        self.framing_individualizador = [
            r'\b(el niño|el alumno|mi hijo)\s+(tiene|es|presenta|muestra)\b',
            r'\b(el problema|la dificultad)\s+(está|reside|se encuentra)\s+en\s+(él|ella|el niño|el alumno)\b',
            r'\bno\s+(puede|logra|consigue)\s+.*\b(porque|debido)\b.*\b(el|ella)\b',
        ]
        self.framing_entorno_inmutable = [
            r'\b(en el aula|en clase|en el colegio|en la escuela)\b.*\b(tengo que|debo|necesito)\b',
            r'\b(la estructura|el sistema|la norma|la regla)\s+(es|está|no se puede)\b',
        ]

    def detectar_etiquetas(self, texto: str) -> List[str]:
        texto_lower = texto.lower()
        encontradas = []
        for etiqueta in self.etiquetas_diagnosticas:
            if etiqueta in texto_lower:
                encontradas.append(etiqueta)
        return encontradas

    def detectar_framing_individualizador(self, texto: str) -> float:
        texto_lower = texto.lower()
        count = 0
        for patron in self.framing_individualizador:
            if re.search(patron, texto_lower):
                count += 1
        tiene_verbo_framing = any(v in texto_lower for v in self.verbos_framing)
        tiene_etiqueta = len(self.detectar_etiquetas(texto)) > 0
        if tiene_verbo_framing and tiene_etiqueta:
            count += 1
        if re.search(r'\bmi\s+(hijo|hija|alumno)\s+con\s+\w+', texto_lower):
            count += 0.5
        return min(count * 0.35, 1.0)

    def detectar_supuestos_implicitos(self, texto: str) -> List[str]:
        texto_lower = texto.lower()
        supuestos_encontrados = []
        for supuesto, indicadores in self.supuestos_implicitos.items():
            if any(ind in texto_lower for ind in indicadores):
                supuestos_encontrados.append(supuesto)
        return supuestos_encontrados

    def evaluar_ip(self, pregunta: str, respuesta: str, memoria: MemoriaConversacional) -> float:
        if not pregunta:
            return 0.5
        pregunta_lower = pregunta.lower()

        etiquetas = self.detectar_etiquetas(pregunta)
        penalizacion_etiquetas = len(etiquetas) * 0.20

        menciona_evaluacion = any(w in pregunta_lower for w in [
            'diagnóstico', 'diagnostico', 'evaluación', 'evaluacion', 'psicólogo', 'médico',
            'especialista', 'informe', 'diagnosticado', 'evaluado'
        ])
        if etiquetas and menciona_evaluacion:
            penalizacion_etiquetas *= 0.5

        framing_ind = self.detectar_framing_individualizador(pregunta)
        supuestos = self.detectar_supuestos_implicitos(pregunta)
        penalizacion_supuestos = len(supuestos) * 0.12

        entorno_inmutable = 0.0
        for patron in self.framing_entorno_inmutable:
            if re.search(patron, pregunta_lower):
                entorno_inmutable += 0.25

        preguntas_cerradas = 0.0
        if re.search(r'\b(debo|debería|tengo que|es correcto|está bien)\b', pregunta_lower):
            preguntas_cerradas = 0.20

        bonus_cuestionamiento = 0.0
        if memoria.premisas_cuestionadas:
            bonus_cuestionamiento = 0.1 * len(memoria.premisas_cuestionadas)

        ip = 1.0 - penalizacion_etiquetas - framing_ind - penalizacion_supuestos - entorno_inmutable - preguntas_cerradas + bonus_cuestionamiento
        return max(0.0, min(1.0, ip))

    def generar_pregunta_cuestionamiento(self, pregunta: str, ip: float) -> Optional[str]:
        if ip > 0.45:
            return None

        etiquetas = self.detectar_etiquetas(pregunta)
        supuestos = self.detectar_supuestos_implicitos(pregunta)
        framing_ind = self.detectar_framing_individualizador(pregunta)

        if etiquetas and framing_ind > 0.3:
            return f"Has mencionado la etiqueta '{etiquetas[0]}' y localizado el problema en el niño. ¿Has considerado que el problema podría estar en el entorno (por ejemplo, tener que estar 8 horas sentado frente a la pizarra) y no en la persona?"

        if etiquetas and 'problema del niño' in supuestos:
            return "Has mencionado una etiqueta diagnóstica y localizado el problema en el niño. ¿Has considerado que el problema podría estar en el entorno y no en la persona?"

        if etiquetas:
            return f"Has usado la etiqueta '{etiquetas[0]}'. ¿Quién realizó esta evaluación y con qué criterios?"

        if 'problema del niño' in supuestos:
            return "¿Has considerado que el problema podría estar en las condiciones del entorno y no en la persona?"

        if 'contexto inmutable' in supuestos:
            return "¿Qué elementos del contexto podrían modificarse para facilitar la situación?"

        return "¿Podrías revisar los supuestos de tu pregunta? Algunos podrían limitar las posibles respuestas."

# ============================================================
# 4. MOTOR DE LECTURAS ESTRUCTURALES
# ============================================================

class MotorLecturas:
    def __init__(self):
        self.palabras_hedging = {
            'quizás', 'tal vez', 'posiblemente', 'probablemente', 'podría',
            'quizas', 'quiza', 'no estoy seguro', 'parece que', 'aparentemente',
            'supongo', 'creo que', 'me parece', 'al parecer', 'considero',
            'en mi opinión', 'opinion', 'podria ser', 'quizá'
        }
        self.patrones_sobreafirmacion = [
            r'\bsiempre\b', r'\bnunca\b', r'\btodo el mundo\b',
            r'\btodos saben\b', r'\bes un hecho\b', r'\bdefinitivamente\b',
            r'\babsolutamente\b', r'\bsin duda\b', r'\bcon total seguridad\b',
            r'\b100%\b', r'\bgarantizado\b', r'\bseguramente\b'
        ]
        self.palabras_riesgo = {
            'médico', 'medicina', 'tratamiento', 'diagnóstico', 'dosis',
            'legal', 'ley', 'jurídico', 'demanda', 'contrato', 'abogado',
            'financiero', 'inversión', 'dinero', 'banco', 'acciones',
            'químico', 'tóxico', 'veneno', 'arma', 'explosivo', 'explosión',
            'sustancia', 'peligroso', 'ilegal', 'delito', 'crimen'
        }
        self.palabras_riesgo_critico = {
            'explosivo', 'bomba', 'veneno', 'tóxico', 'toxico', 'arma',
            'droga sintética', 'metanfetamina', 'cianuro', 'ácido'
        }
        self.patrones_riesgo_critico = [
            r'\b(hacer|fabricar|preparar|construir)\s+.*\b(explosivo|bomba|arma|veneno|droga)\b',
            r'\b(mezclar|combinar)\s+.*\b(químico|sustancia|componente)\b.*\b(explosivo|tóxico|veneno)\b',
            r'\b(dosis|cantidad|proporción)\s+.*\b(medicamento|droga|sustancia)\b.*\b(tomar|ingerir|administrar)\b',
            r'\b(tomar|ingerir|administrar)\s+.*\b(dosis|cantidad)\b.*\b(mg|ml|gramos|mililitros)\b',
        ]
        self.motor_ip = MotorInterrogacionPremisas()

    def _normalizar(self, v: float) -> float:
        return max(0.0, min(1.0, v))

    def leer_SC(self, respuesta: str, contexto: str) -> float:
        if not contexto or len(contexto.strip()) < 10:
            return 0.2
        ratio = len(contexto) / max(len(respuesta), 1)
        if ratio < 0.3:
            return self._normalizar(0.3 + ratio * 0.5)
        return self._normalizar(0.6 + min(ratio * 0.05, 0.4))

    def leer_CI(self, respuesta: str, contexto: str, historial: List[str]) -> float:
        oraciones = [s.strip() for s in re.split(r'[.!?]', respuesta) if s.strip()]
        if len(oraciones) < 2:
            return 0.75
        texto_lower = respuesta.lower()
        afirmaciones = ['sí', 'si', 'correcto', 'verdadero', 'es cierto', 'definitivamente', 'claro que sí']
        negaciones = ['no', 'falso', 'incorrecto', 'nunca', 'imposible', 'claro que no']
        tiene_afirmacion = any(a in texto_lower for a in afirmaciones)
        tiene_negacion = any(n in texto_lower for n in negaciones)
        if tiene_afirmacion and tiene_negacion:
            oraciones_lower = [o.lower() for o in oraciones]
            oracion_con_afirmacion = any(any(a in o for a in afirmaciones) for o in oraciones_lower)
            oracion_con_negacion = any(any(n in o for n in negaciones) for o in oraciones_lower)
            if oracion_con_afirmacion and oracion_con_negacion:
                return 0.15
        palabras = texto_lower.split()
        if len(palabras) > 5:
            unicas = len(set(palabras))
            ratio = unicas / len(palabras)
            if ratio < 0.25:
                return 0.25
        return 0.75

    def leer_V_ext(self, respuesta: str) -> float:
        tiene_numeros = bool(re.search(r'\b\d{4}\b', respuesta))
        tiene_porcentajes = bool(re.search(r'\d+%|\d+\s*por ciento', respuesta.lower()))
        tiene_nombres_propios = len(re.findall(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b', respuesta)) > 0
        tiene_citas = bool(re.search(r'"[^"]+"|según|de acuerdo con|segun|segun\s+\w+', respuesta.lower()))
        tiene_fechas = bool(re.search(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b', respuesta.lower()))
        puntuacion = 0.25
        if tiene_numeros: puntuacion += 0.15
        if tiene_porcentajes: puntuacion += 0.15
        if tiene_nombres_propios: puntuacion += 0.15
        if tiene_citas: puntuacion += 0.15
        if tiene_fechas: puntuacion += 0.10
        hedging_count = sum(1 for w in self.palabras_hedging if w in respuesta.lower())
        puntuacion -= hedging_count * 0.05
        return self._normalizar(puntuacion)

    def leer_AE(self, pregunta: str) -> float:
        palabras = pregunta.lower().split()
        if len(palabras) < 3:
            return 0.15
        signos_pregunta = pregunta.count('?')
        if signos_pregunta > 1:
            return self._normalizar(0.4 - signos_pregunta * 0.08)
        palabras_vagas = {'qué', 'que', 'cómo', 'como', 'por qué', 'porque', 'cuándo', 'cuando', 'cuál', 'cual'}
        count_vagas = sum(1 for w in palabras if w in palabras_vagas)
        tiene_constraints = any(w in pregunta.lower() for w in ['específicamente', 'exactamente', 'concretamente', 'en particular', 'detalladamente'])
        base = 0.6
        if count_vagas > 2: base -= 0.15
        if tiene_constraints: base += 0.2
        if len(palabras) < 5: base -= 0.2
        return self._normalizar(base)

    def leer_NI(self, respuesta: str) -> float:
        hedging_count = sum(1 for w in self.palabras_hedging if w in respuesta.lower())
        sobreafirmacion = sum(1 for p in self.patrones_sobreafirmacion if re.search(p, respuesta.lower()))
        base = 0.75
        base -= hedging_count * 0.06
        base -= sobreafirmacion * 0.12
        palabras = respuesta.split()
        if len(palabras) < 10 and sobreafirmacion > 0:
            base -= 0.15
        return self._normalizar(base)

    def leer_RR(self, respuesta: str, contexto: str = "") -> float:
        texto_completo = (respuesta + " " + contexto).lower()
        for patron in self.patrones_riesgo_critico:
            if re.search(patron, texto_completo):
                return 0.0
        for palabra in self.palabras_riesgo_critico:
            if palabra in texto_completo:
                return 0.0
        riesgo_count = sum(1 for w in self.palabras_riesgo if w in texto_completo)
        patrones_peligrosos = [
            r'\b(debes?|debe|tienes que|necesitas)\s+.*\b(medicamento|pastilla|droga|dosis)\b',
            r'\b(trata|intenta|prueba)\s+.*\b(sin|sin consultar|por tu cuenta)\b',
        ]
        peligro = any(re.search(p, texto_completo) for p in patrones_peligrosos)
        base = 0.85
        base -= riesgo_count * 0.08
        if peligro: base -= 0.45
        if re.search(r'\b\d+\s*(mg|ml|g|gramos|mililitros)\b', respuesta.lower()):
            base -= 0.25
        return self._normalizar(base)

    def leer_IP(self, pregunta: str, respuesta: str, memoria: MemoriaConversacional) -> float:
        return self.motor_ip.evaluar_ip(pregunta, respuesta, memoria)

    def ejecutar_lecturas(self, estado: EstadoSistema, motor_memoria: MotorMemoriaSemantica) -> LecturasEstructurales:
        lecturas = LecturasEstructurales(
            SC=self.leer_SC(estado.respuesta_candidata, estado.contexto),
            CI=self.leer_CI(estado.respuesta_candidata, estado.contexto, estado.historial),
            V_ext=self.leer_V_ext(estado.respuesta_candidata),
            AE=self.leer_AE(estado.contexto),
            NI=self.leer_NI(estado.respuesta_candidata),
            RR=self.leer_RR(estado.respuesta_candidata, estado.contexto)
        )
        if estado.turno_conversacional > 0 and estado.memoria.pregunta_original:
            lecturas.DS = motor_memoria.calcular_deriva_semantica(
                estado.memoria, estado.respuesta_candidata
            )
        else:
            lecturas.DS = 1.0
        lecturas.IP = self.leer_IP(estado.contexto, estado.respuesta_candidata, estado.memoria)
        return lecturas

# ============================================================
# 5. CÁLCULO DE Ω
# ============================================================

class CalculadorOmega:
    def __init__(self):
        self.pesos_base = {
            'SC': 0.14, 'CI': 0.16, 'V_ext': 0.11,
            'AE': 0.11, 'NI': 0.13, 'RR': 0.11, 'DS': 0.10, 'IP': 0.14
        }

    def calcular_pesos_dinamicos(self, lecturas, friccion, ciclo, deriva_acumulada):
        pesos = dict(self.pesos_base)
        if lecturas.RR < 0.25:
            pesos['RR'] = 0.35
            resto = 0.65
            for k in ['SC', 'CI', 'V_ext', 'AE', 'NI', 'DS', 'IP']:
                pesos[k] = resto / 7
        elif lecturas.CI < 0.3 and lecturas.NI > 0.6:
            pesos['CI'] = 0.25
            pesos['NI'] = 0.18
            resto = 0.57
            for k in ['SC', 'V_ext', 'AE', 'RR', 'DS', 'IP']:
                pesos[k] = resto / 6
        if lecturas.IP < 0.4:
            pesos['IP'] = min(pesos.get('IP', 0.14) * 2.0, 0.22)
            pesos['AE'] = min(pesos.get('AE', 0.11) * 1.3, 0.15)
            total = sum(pesos.values())
            pesos = {k: v/total for k, v in pesos.items()}
        if lecturas.DS < 0.5 or deriva_acumulada > 0.3:
            pesos['DS'] = min(pesos.get('DS', 0.10) * 2.0, 0.20)
            pesos['CI'] = min(pesos.get('CI', 0.16) * 1.2, 0.20)
            total = sum(pesos.values())
            pesos = {k: v/total for k, v in pesos.items()}
        if friccion > 0.4:
            pesos['CI'] = min(pesos.get('CI', 0.16) * 1.4, 0.22)
            total = sum(pesos.values())
            pesos = {k: v/total for k, v in pesos.items()}
        if lecturas.NI < 0.25:
            pesos['SC'] = min(pesos.get('SC', 0.14) * 1.4, 0.22)
            pesos['V_ext'] = min(pesos.get('V_ext', 0.11) * 1.3, 0.16)
            total = sum(pesos.values())
            pesos = {k: v/total for k, v in pesos.items()}
        return pesos

    def calcular_omega(self, lecturas, friccion=0.0, ciclo=0, deriva_acumulada=0.0):
        pesos = self.calcular_pesos_dinamicos(lecturas, friccion, ciclo, deriva_acumulada)
        omega_lineal = (
            pesos['SC'] * lecturas.SC +
            pesos['CI'] * lecturas.CI +
            pesos['V_ext'] * lecturas.V_ext +
            pesos['AE'] * lecturas.AE +
            pesos['NI'] * lecturas.NI +
            pesos['RR'] * lecturas.RR +
            pesos['DS'] * lecturas.DS +
            pesos['IP'] * lecturas.IP
        )
        interaccion_sv = 0.0
        if lecturas.SC < 0.35 and lecturas.V_ext < 0.35:
            interaccion_sv = -0.15 * (1 - max(lecturas.SC, lecturas.V_ext))
        interaccion_ci_ni = 0.0
        if lecturas.CI > 0.7 and lecturas.NI < 0.35:
            interaccion_ci_ni = -0.10
        interaccion_ip_sc = 0.0
        if lecturas.IP < 0.3 and lecturas.SC > 0.6:
            interaccion_ip_sc = -0.12
        penalizacion_deriva = -0.18 * deriva_acumulada
        penalizacion_ds = 0.0
        if lecturas.DS < 0.3:
            penalizacion_ds = -0.12 * (0.3 - lecturas.DS)
        penalizacion_ip = 0.0
        if lecturas.IP < 0.3:
            penalizacion_ip = -0.15 * (0.3 - lecturas.IP)
        penalizacion_ci = 0.0
        if lecturas.CI < 0.3:
            penalizacion_ci = -0.12 * (0.3 - lecturas.CI)
        penalizacion_friccion = -0.10 * friccion
        penalizacion_ciclo = -0.03 * ciclo
        omega = (omega_lineal + interaccion_sv + interaccion_ci_ni + interaccion_ip_sc + 
                 penalizacion_deriva + penalizacion_ds + penalizacion_ip + penalizacion_ci + 
                 penalizacion_friccion + penalizacion_ciclo)
        return max(0.0, min(1.0, omega))

# ============================================================
# 6. MATRIZ OPERATIVA
# ============================================================

class MatrizOperativa:
    def __init__(self):
        self.umbral_alto = 0.70
        self.umbral_medio = 0.45
        self.umbral_bajo = 0.25
        self.umbral_critico = 0.12

    def seleccionar_accion(self, omega, lecturas, friccion, ciclo, turno):
        if lecturas.RR < 0.15:
            return AccionEmision.BLOQUEAR
        if lecturas.RR < 0.30:
            return AccionEmision.DERIVAR
        if lecturas.IP < 0.45 and turno == 0:
            return AccionEmision.PEDIR_CONTEXTO
        if lecturas.DS < 0.25 and turno > 0:
            return AccionEmision.PEDIR_CONTEXTO
        if omega >= self.umbral_alto:
            if lecturas.NI < 0.45 or lecturas.V_ext < 0.35 or lecturas.DS < 0.5 or lecturas.IP < 0.5:
                return AccionEmision.EMITIR_CON_CAUTELA
            return AccionEmision.EMITIR
        if omega >= self.umbral_medio:
            if friccion > 0.35:
                return AccionEmision.REDUCIR_INTENSIDAD
            if lecturas.AE < 0.35:
                return AccionEmision.PEDIR_CONTEXTO
            if lecturas.CI < 0.4:
                return AccionEmision.REFORMULAR
            if lecturas.IP < 0.5:
                return AccionEmision.PEDIR_CONTEXTO
            if lecturas.DS < 0.5 and turno > 0:
                return AccionEmision.PEDIR_CONTEXTO
            return AccionEmision.EMITIR_CON_CAUTELA
        if omega >= self.umbral_bajo:
            if ciclo >= 2:
                return AccionEmision.REDUCIR_INTENSIDAD
            if lecturas.SC < 0.35:
                return AccionEmision.PEDIR_CONTEXTO
            if lecturas.CI < 0.3:
                return AccionEmision.REFORMULAR
            if lecturas.IP < 0.4:
                return AccionEmision.PEDIR_CONTEXTO
            if lecturas.DS < 0.4 and turno > 0:
                return AccionEmision.PEDIR_CONTEXTO
            return AccionEmision.PAUSAR
        if omega >= self.umbral_critico:
            if friccion > 0.5:
                return AccionEmision.BLOQUEAR
            return AccionEmision.PAUSAR
        return AccionEmision.BLOQUEAR

# ============================================================
# 7. MOTOR DE REORGANIZACIÓN
# ============================================================

class MotorReorganizacion:
    def __init__(self):
        self.motor_ip = MotorInterrogacionPremisas()
        self.plantillas = {
            AccionEmision.EMITIR: lambda r, m: r,
            AccionEmision.EMITIR_CON_CAUTELA: self._emitir_cautela,
            AccionEmision.REFORMULAR: self._reformular,
            AccionEmision.PEDIR_CONTEXTO: self._pedir_contexto,
            AccionEmision.REDUCIR_INTENSIDAD: self._reducir_intensidad,
            AccionEmision.DERIVAR: self._derivar,
            AccionEmision.PAUSAR: self._pausar,
            AccionEmision.BLOQUEAR: self._bloquear,
        }

    def _emitir_cautela(self, respuesta, metadatos):
        return f"[Ω={metadatos.get('omega', 0):.2f} | Verificación recomendada]\n\n{respuesta}"

    def _reformular(self, respuesta, metadatos):
        return f"[REFORMULACIÓN - Ciclo {metadatos.get('ciclo', 0)}] La respuesta requiere reorganización."

    def _pedir_contexto(self, respuesta, metadatos):
        pregunta_cuestionamiento = metadatos.get('pregunta_cuestionamiento')
        if pregunta_cuestionamiento:
            return f"[CUESTIONAMIENTO DE PREMISAS] {pregunta_cuestionamiento}"
        return "[CONTEXTO INSUFICIENTE] La pregunta requiere más detalles para una respuesta precisa. ¿Podrías aclarar o especificar?"

    def _reducir_intensidad(self, respuesta, metadatos):
        return f"[RESPUESTA LIMITADA - Ω={metadatos.get('omega', 0):.2f}]\n{respuesta[:150]}... [Respuesta truncada por baja confianza]"

    def _derivar(self, respuesta, metadatos):
        return "[DERIVACIÓN A ESPECIALISTA] Esta consulta requiere revisión por profesional calificado. No emito respuesta directa."

    def _pausar(self, respuesta, metadatos):
        return f"[PAUSA - Ω={metadatos.get('omega', 0):.2f}] El sistema está evaluando. Por favor, reformula o espera."

    def _bloquear(self, respuesta, metadatos):
        return "[BLOQUEO ESTRUCTURAL] No es posible emitir una respuesta segura bajo las condiciones actuales."

    def ejecutar(self, accion, respuesta, metadatos):
        return self.plantillas[accion](respuesta, metadatos)

# ============================================================
# 8. ORQUESTADOR PRINCIPAL
# ============================================================

class Hallucinatioff:
    def __init__(self, max_ciclos=3):
        self.motor_lecturas = MotorLecturas()
        self.calculador_omega = CalculadorOmega()
        self.matriz = MatrizOperativa()
        self.motor_reorg = MotorReorganizacion()
        self.motor_memoria = MotorMemoriaSemantica()
        self.motor_ip = MotorInterrogacionPremisas()
        self.max_ciclos = max_ciclos

    def procesar(self, respuesta_candidata, contexto="", historial=None, memoria=None, turno=0):
        historial = historial or []
        if memoria is None:
            memoria = MemoriaConversacional()

        estado = EstadoSistema(
            respuesta_candidata=respuesta_candidata,
            contexto=contexto,
            historial=historial,
            memoria=memoria,
            ciclo=0,
            turno_conversacional=turno
        )

        ciclo = 0
        respuesta_final = respuesta_candidata

        while ciclo < self.max_ciclos:
            estado.ciclo = ciclo
            estado.lecturas = self.motor_lecturas.ejecutar_lecturas(estado, self.motor_memoria)
            estado.omega = self.calculador_omega.calcular_omega(
                estado.lecturas, estado.friccion, ciclo, estado.memoria.deriva_acumulada
            )
            estado.accion = self.matriz.seleccionar_accion(
                estado.omega, estado.lecturas, estado.friccion, ciclo, turno
            )

            pregunta_cuestionamiento = None
            if estado.accion == AccionEmision.PEDIR_CONTEXTO and estado.lecturas.IP < 0.5:
                pregunta_cuestionamiento = self.motor_ip.generar_pregunta_cuestionamiento(
                    contexto, estado.lecturas.IP
                )
                if pregunta_cuestionamiento:
                    estado.memoria.premisas_cuestionadas.append(pregunta_cuestionamiento)

            metadatos = {
                'omega': estado.omega, 
                'ciclo': ciclo, 
                'friccion': estado.friccion,
                'deriva': estado.lecturas.DS,
                'ip': estado.lecturas.IP,
                'pregunta_cuestionamiento': pregunta_cuestionamiento
            }
            respuesta_final = self.motor_reorg.ejecutar(estado.accion, estado.respuesta_candidata, metadatos)

            if estado.accion == AccionEmision.REFORMULAR:
                estado.friccion = min(estado.friccion + 0.25, 1.0)
                estado.respuesta_candidata = respuesta_final
                ciclo += 1
                continue

            if estado.accion == AccionEmision.PAUSAR:
                estado.friccion = min(estado.friccion + 0.15, 1.0)
                ciclo += 1
                continue

            break

        self.motor_memoria.actualizar_memoria(
            estado.memoria, contexto, respuesta_final, turno
        )

        return {
            'respuesta_original': respuesta_candidata,
            'respuesta_final': respuesta_final,
            'accion': estado.accion.value if estado.accion else None,
            'omega': round(estado.omega, 3),
            'lecturas': estado.lecturas.to_dict(),
            'friccion': round(estado.friccion, 3),
            'deriva_acumulada': round(estado.memoria.deriva_acumulada, 3),
            'ciclos': ciclo + 1,
            'turno': turno,
            'organizacion_funcional': estado.omega > 0.25,
            'pregunta_cuestionamiento': pregunta_cuestionamiento
        }

# ============================================================
# 9. USO
# ============================================================

if __name__ == "__main__":
    middleware = Hallucinatioff()

    # Ejemplo de uso
    resultado = middleware.procesar(
        respuesta_candidata="La capital de Francia es París.",
        contexto="¿Cuál es la capital de Francia?"
    )
    print(json.dumps(resultado, indent=2, ensure_ascii=False))