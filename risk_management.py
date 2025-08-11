# risk_management.py
# Gestión de riesgo con Take Profit y Stop Loss dinámicos por modo

def calcular_tp_sl(precio_entrada, modo="swing"):
    """
    Calcula Take Profit (TP) y Stop Loss (SL) basado en el modo de operación.
    
    Args:
        precio_entrada (float): Precio al que se abrió la posición
        modo (str): "scalping", "intradia" o "swing"
    
    Returns:
        tuple: (take_profit, stop_loss)
    """
    if modo == "scalping":
        # Scalping: ganancias rápidas, riesgo bajo
        take_profit = precio_entrada * 1.01    # +1%
        stop_loss = precio_entrada * 0.995     # -0.5%
    
    elif modo == "intradia":
        # Intradía: captura movimientos del día
        take_profit = precio_entrada * 1.03    # +3%
        stop_loss = precio_entrada * 0.985     # -1.5%
    
    elif modo == "swing":
        # Swing: tendencias de mediano plazo
        take_profit = precio_entrada * 1.05    # +5%
        stop_loss = precio_entrada * 0.97      # -3%
    
    else:
        # Por defecto (seguro)
        take_profit = precio_entrada * 1.04
        stop_loss = precio_entrada * 0.98

    return round(take_profit, 2), round(stop_loss, 2)


def gestion_riesgo_adaptativa(balance_usd, volatilidad_atr, modo="swing"):
    """
    Ajusta el tamaño de la posición según el riesgo y volatilidad.
    
    Args:
        balance_usd (float): Saldo actual en USDT
        volatilidad_atr (float): Valor de ATR (volatilidad)
        modo (str): Modo de operación
    
    Returns:
        float: Porcentaje de riesgo ajustado (ej. 1.0 = 1% del balance)
    """
    base_riesgo = 1.0  # 1% del balance como base

    # Ajuste por volatilidad
    if volatilidad_atr and volatilidad_atr > 1000:
        base_riesgo *= 0.5  # Reduce riesgo si alta volatilidad

    # Ajuste por modo
    if modo == "scalping":
        base_riesgo *= 0.5  # Menor riesgo por operaciones rápidas
    elif modo == "swing":
        base_riesgo *= 1.5  # Mayor riesgo por tendencias largas

    return min(base_riesgo, 2.0)  # Máximo 2% de riesgo


def trailing_stop(precio_actual, precio_entrada, max_profit_pct, factor=0.5):
    """
    Trailing Stop: sigue al precio y protege ganancias.
    
    Args:
        precio_actual (float): Precio actual del activo
        precio_entrada (float): Precio de entrada
        max_profit_pct (float): Máximo beneficio alcanzado (en %)
        factor (float): Qué porcentaje del beneficio proteger (ej. 0.5 = 50%)
    
    Returns:
        float or None: Precio del trailing stop, o None si no aplica
    """
    current_profit_pct = (precio_actual / precio_entrada) - 1
    
    if current_profit_pct >= max_profit_pct * factor:
        # Activar trailing stop al 99.5% del precio actual
        return precio_actual * 0.995
    
    return None