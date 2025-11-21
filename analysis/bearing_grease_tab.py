"""
CÓDIGO CORREGIDO: Cálculo de K_Factor para Journal Bearings
Version: Streamlit Fixed (Igualado a Tkinter & Reporte de Roberto)
Date: 2025

Este módulo contiene las funciones para calcular los factores K.
SE HA CORREGIDO PARA QUE "HIGH" SE CONSIDERE "SEVERE" EN EL FACTOR K_FC.
"""

import pandas as pd
import numpy as np
import re


# ============================================================================
# FUNCIONES DE FACTORES K INDIVIDUALES
# ============================================================================

def get_k_ft(operating_temp_str: str) -> float:
    """
    K_Ft - Factor de Corrección por Temperatura
    """
    if pd.isna(operating_temp_str):
        return 1.0
    
    temp_matches = re.findall(r'(\d+\.?\d*)°?F', str(operating_temp_str))
    
    if not temp_matches:
        return 1.0
    
    temps = [float(t) for t in temp_matches]
    avg_temp = sum(temps) / len(temps)
    
    if avg_temp < 150:
        return 1.0
    elif 150 <= avg_temp <= 175:
        return 0.5
    elif 175 < avg_temp <= 200:
        return 0.2
    else:
        return 0.1


def get_k_fc(contaminant_index_text: str, contaminant_likelihood_text: str) -> float:
    """
    K_Fc - Factor de Corrección por Contaminación
    
    CORRECCIÓN (Roberto/Tkinter):
    Se agrega 'high' a la condición de severidad para que el Datareport
    no le asigne una calificación inferior (Low/Medium).
    """
    # Identificar tipo de contaminante
    ci_type = None
    ci_lower = str(contaminant_index_text).lower()
    
    if 'earthen' in ci_lower or 'paper' in ci_lower:
        ci_type = 'earthen'
    elif 'organic' in ci_lower or 'food' in ci_lower:
        ci_type = 'organic'
    elif 'heavy' in ci_lower or 'mining' in ci_lower or 'rock' in ci_lower:
        ci_type = 'heavy'
    elif 'metal' in ci_lower or 'foundry' in ci_lower:
        ci_type = 'metal'
    
    # Verificar nivel de severidad
    cl_lower = str(contaminant_likelihood_text).lower()
    
    # ⚠️ CRITICAL FIX: Agregamos 'high' para igualar a Tkinter y reporte
    is_severe = ('severe' in cl_lower or 'extreme' in cl_lower or 'high' in cl_lower)
    
    # Aplicar matriz de decisión
    if is_severe:
        # Condiciones severas (Incluye High, Severe, Extreme)
        if ci_type in ['earthen', 'organic']:
            return 0.7
        elif ci_type in ['heavy', 'metal']:
            return 0.2  # Esto es lo que da tu Tkinter con "High"
    else:
        # Condiciones normales/bajas (Solo Low, Medium)
        if ci_type in ['earthen', 'organic']:
            return 1.0
        elif ci_type in ['heavy', 'metal']:
            return 0.4
    
    return 1.0


def get_k_fh(humidity_text: str, water_contact_text: str) -> float:
    """
    K_Fh - Factor de Corrección por Humedad y Contacto con Agua
    """
    wcc_lower = str(water_contact_text).lower()
    
    # Verificar condiciones severas de agua
    severe_water_terms = ["washdowns", "severe water", "submerged"]
    if any(term in wcc_lower for term in severe_water_terms):
        return 0.1
    
    # Verificar condiciones moderadas de agua
    moderate_water_terms = ["steam/spray", "steam", "spray", "mild water", 
                           "moderate water", "nearby water"]
    if any(term in wcc_lower for term in moderate_water_terms):
        return 0.4
    
    # Si no hay condiciones especiales de agua, verificar humedad
    try:
        humidity_matches = re.findall(r'(\d+\.?\d*)', str(humidity_text))
        if humidity_matches:
            humidity_value = float(humidity_matches[0])
            if humidity_value >= 75:
                return 0.7
    except (ValueError, AttributeError):
        pass
    
    return 1.0


def get_k_fv(vibration_text: str) -> float:
    """
    K_Fv - Factor de Corrección por Vibración
    """
    vib_str = str(vibration_text).strip().lower()
    
    if "> 0.4" in vib_str or ">0.4" in vib_str:
        return 0.3
    elif "0.2 to 0.4" in vib_str or "0.2-0.4" in vib_str:
        return 0.6
    else:
        return 1.0


def get_k_fp(position_text: str) -> float:
    """
    K_Fp - Factor de Corrección por Posición
    """
    pos_lower = str(position_text).lower()
    
    if 'vertical' in pos_lower:
        return 0.3
    elif '45' in pos_lower:
        return 0.5
    else:
        return 1.0


def get_k_fd(bearing_type_text: str) -> float:
    """
    K_Fd - Factor de Corrección por Diseño del Bearing
    """
    design_lower = str(bearing_type_text).lower()
    
    if 'ball' in design_lower:
        return 10.0
    elif 'cylindrical' in design_lower or 'needle' in design_lower:
        return 5.0
    elif 'tapered' in design_lower or 'spherical' in design_lower:
        return 1.0
    elif 'journal' in design_lower or 'bushing' in design_lower:
        return 1.0
    else:
        return 1.0


# ============================================================================
# FUNCIÓN PRINCIPAL: CALCULAR K_FACTOR TOTAL
# ============================================================================

def calculate_k_factor_complete(row_data: dict) -> dict:
    """
    Calcula TODOS los factores K para un journal bearing y el factor total.
    """
    k_ft = get_k_ft(row_data.get('(D) Operating Temperature'))
    k_fc = get_k_fc(
        row_data.get('(D) Contaminant Abrasive Index'),
        row_data.get('(D) Contaminant Likelihood')
    )
    k_fh = get_k_fh(
        row_data.get('(D) Average Relative Humidity'),
        row_data.get('(D) Water Contact Conditions')
    )
    k_fv = get_k_fv(row_data.get('(D) Vibration'))
    k_fp = get_k_fp(row_data.get('(D) Position'))
    k_fd = get_k_fd(row_data.get('(D) Bearing Type'))
    
    # Multiplicar todos los factores
    k_total = k_ft * k_fc * k_fh * k_fv * k_fp * k_fd
    
    return {
        'K_Ft': k_ft,
        'K_Fc': k_fc,
        'K_Fh': k_fh,
        'K_Fv': k_fv,
        'K_Fp': k_fp,
        'K_Fd': k_fd,
        'K_Total': k_total
    }


# ============================================================================
# CÁLCULO DE FRECUENCIA PARA JOURNAL BEARINGS
# ============================================================================

def calculate_journal_bearing_frequency(
    shaft_diameter_mm: float,
    bearing_width_mm: float,
    runtime_percentage_text: str,
    k_total: float
) -> dict:
    """
    Calcula la frecuencia de re-engrase para un journal bearing.
    Fórmula: t_grease = (dc_clearance × area × Oh × 0.5) / K
    """
    FILM_THICKNESS_INCHES = 0.001
    MM_TO_INCHES = 1 / 25.4
    MAX_FREQUENCY_HOURS = 8760  # 1 año
    
    d_inner_inches = shaft_diameter_mm * MM_TO_INCHES
    w_width_inches = bearing_width_mm * MM_TO_INCHES
    
    dc_clearance = 2 * FILM_THICKNESS_INCHES
    area_sq_inches = np.pi * d_inner_inches * w_width_inches
    
    runtime_map = {
        "<10%": 0.1,
        "10 to 30%": 0.3,
        "30 to 60%": 0.6,
        "60 to 90%": 0.9,
        ">90%": 1.0
    }
    
    runtime_percentage = runtime_map.get(str(runtime_percentage_text).strip(), 0.9)
    oh_hours_per_week = 168 * runtime_percentage
    
    # Evitar división por cero
    if k_total == 0:
        return {
            'frequency_hours': 0,
            'frequency_unit': 'Error (K=0)',
            'oh_hours_per_week': oh_hours_per_week
        }

    # Fórmula correcta (Dividido por K)
    frequency_hours = (dc_clearance * area_sq_inches * oh_hours_per_week * 0.5) / k_total
    
    if frequency_hours > MAX_FREQUENCY_HOURS:
        frequency_hours = MAX_FREQUENCY_HOURS
    
    return {
        'frequency_hours': frequency_hours,
        'frequency_unit': 'Hours',
        'oh_hours_per_week': oh_hours_per_week
    }


# ============================================================================
# FUNCIÓN INTEGRADA PARA STREAMLIT
# ============================================================================

def process_journal_bearing_complete(row_data: dict) -> dict:
    """
    Función completa que procesa un journal bearing.
    """
    k_factors = calculate_k_factor_complete(row_data)
    
    frequency_result = calculate_journal_bearing_frequency(
        shaft_diameter_mm=float(row_data.get('(D) Shaft Diameter', 0)),
        bearing_width_mm=float(row_data.get('(D) Bearing Width', 0)),
        runtime_percentage_text=row_data.get('(D) Runtime Percentage', '>90%'),
        k_total=k_factors['K_Total']
    )
    
    return {
        **k_factors,
        **frequency_result
    }
