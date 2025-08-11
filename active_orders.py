# active_orders.py
# Manejo de posiciones activas con Take Profit y Stop Loss
# Compatible con scalping, intradía y swing

from risk_management import calcular_tp_sl
import time
import logging

# Lista para almacenar posiciones abiertas
active_positions = []

def abrir_posicion(symbol, quantity, entry_price, modo):
    """
    Abre una posición y registra Take Profit y Stop Loss.
    
    Args:
        symbol (str): Par de trading (ej. BTCUSDT)
        quantity (float): Cantidad de BTC comprada
        entry_price (float): Precio de entrada
        modo (str): "scalping", "intradia", "swing"
    """
    global active_positions

    # Calcular TP y SL usando la función de risk_management
    take_profit, stop_loss = calcular_tp_sl(entry_price, modo)

    position = {
        "symbol": symbol,
        "quantity": quantity,
        "entry_price": entry_price,
        "modo": modo,
        "take_profit": take_profit,
        "stop_loss": stop_loss,
        "status": "abierta",
        "timestamp": time.time()
    }

    active_positions.append(position)

    logging.info(f"✅ POSICIÓN ABIERTA: {quantity:.6f} {symbol} a ${entry_price:,.2f}")
    logging.info(f"🎯 Take Profit: ${take_profit:,.2f}")
    logging.info(f"🛑 Stop Loss: ${stop_loss:,.2f}")


def verificar_ordenes(client):
    """
    Verifica si el precio actual alcanzó el Take Profit o Stop Loss.
    Si lo alcanza, cierra la posición (simula o ejecuta venta).
    
    Args:
        client (binance.Client): Cliente de Binance
    """
    global active_positions

    if not active_positions:
        return  # No hay posiciones para verificar

    positions_revisadas = []

    for pos in active_positions:
        try:
            # Obtener precio actual
            ticker = client.get_symbol_ticker(symbol=pos["symbol"])
            precio_actual = float(ticker['price'])

            # Verificar Take Profit
            if pos["take_profit"] and precio_actual >= pos["take_profit"]:
                logging.info(f"🎯 TAKE PROFIT ALCANZADO | {pos['symbol']} | Precio: ${precio_actual:,.2f}")
                logging.info(f"💰 Ganancia: {((precio_actual / pos['entry_price']) - 1) * 100:.2f}%")
                # Aquí puedes integrar una orden de venta real
                continue  # No se vuelve a agregar a la lista

            # Verificar Stop Loss
            elif pos["stop_loss"] and precio_actual <= pos["stop_loss"]:
                logging.info(f"🛑 STOP LOSS ALCANZADO | {pos['symbol']} | Precio: ${precio_actual:,.2f}")
                logging.info(f"📉 Pérdida: {((precio_actual / pos['entry_price']) - 1) * 100:.2f}%")
                # Aquí puedes integrar una orden de venta real
                continue  # No se vuelve a agregar

            # Si no se cierra, mantener en seguimiento
            positions_revisadas.append(pos)

        except Exception as e:
            logging.error(f"❌ Error al verificar posición: {e}")

    # Actualizar lista de posiciones activas
    active_positions = positions_revisadas


def cerrar_todas_las_posiciones():
    """
    Cierra todas las posiciones activas (útil al detener el bot)
    """
    global active_positions
    if active_positions:
        logging.info(f"⚠️ Cerrando {len(active_positions)} posiciones activas...")
        active_positions.clear()
    else:
        logging.info("✅ No hay posiciones activas para cerrar.")


# === Función de ayuda: Mostrar estado actual ===
def mostrar_estado():
    """
    Muestra cuántas posiciones están activas
    """
    if active_positions:
        logging.info(f"📊 Posiciones activas: {len(active_positions)}")
        for i, pos in enumerate(active_positions):
            logging.info(f"   {i+1}. {pos['modo'].upper()}: ${pos['entry_price']:,.2f} | TP: ${pos['take_profit']:,.2f} | SL: ${pos['stop_loss']:,.2f}")
    else:
        logging.info("📊 No hay posiciones activas")