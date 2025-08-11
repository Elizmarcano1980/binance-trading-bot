# trading_bot.py
# Bot de trading con múltiples modos: Scalping (M1), Intradía (M15), Swing (H1)
# Ajustado para bajo saldo. Compatible con TP/SL, horario de México y alertas
import os
import time
import logging
import json
from datetime import datetime
import pytz
from binance.client import Client
from binance.exceptions import BinanceAPIException
from cryptography.fernet import Fernet
from dotenv import load_dotenv
from decimal import Decimal, ROUND_DOWN

# === FORZAR UTF-8 PARA EVITAR ERRORES DE CODIFICACION ===
import sys
import codecs
if sys.stdout.encoding != 'utf-8':
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'replace')

# === CARGAR VARIABLES DEL .ENV ===
load_dotenv()

# === CONFIGURACIÓN DE ZONA HORARIA (MÉXICO) ===
TIMEZONE = pytz.timezone("America/Mexico_City")

def dentro_de_horario(inicio="09:00", fin="18:00"):
    ahora = datetime.now(TIMEZONE).time()
    horario_inicio = datetime.strptime(inicio, "%H:%M").time()
    horario_fin = datetime.strptime(fin, "%H:%M").time()
    return horario_inicio <= ahora <= horario_fin

# === CONFIGURACIÓN DE LOGS ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# === FUNCION PARA DESENCRIPTAR LAS CLAVES ===
def decrypt_key(encrypted_key):
    try:
        with open("secret.key", "rb") as key_file:
            fernet_key = key_file.read()
        fernet = Fernet(fernet_key)
        return fernet.decrypt(encrypted_key.encode()).decode()
    except Exception as e:
        logging.error(f"Error al desencriptar la clave: {e}")
        return None

# === CARGAR Y VERIFICAR CLAVES DESDE .ENV ===
API_KEY_ENC = os.getenv("BINANCE_API_KEY_ENC")
API_SECRET_ENC = os.getenv("BINANCE_API_SECRET_ENC")

if not API_KEY_ENC:
    logging.error("Error: BINANCE_API_KEY_ENC no encontrada en .env")
    exit()
if not API_SECRET_ENC:
    logging.error("Error: BINANCE_API_SECRET_ENC no encontrada en .env")
    exit()

# Desencriptar claves
api_key = decrypt_key(API_KEY_ENC)
api_secret = decrypt_key(API_SECRET_ENC)

if not api_key or not api_secret:
    logging.error("Error: No se pudieron desencriptar las claves")
    exit()

# === CONEXION A BINANCE TESTNET ===
try:
    client = Client(api_key, api_secret, testnet=True)
    account = client.get_account()
    logging.info("✅ Conexión exitosa a Binance Testnet")

    # Mostrar saldos
    usdt_asset = next((a for a in account['balances'] if a['asset'] == 'USDT'), None)
    btc_asset = next((a for a in account['balances'] if a['asset'] == 'BTC'), None)
    
    usdt_balance = float(usdt_asset['free']) if usdt_asset else 0.0
    btc_balance = float(btc_asset['free']) if btc_asset else 0.0

    logging.info(f"💰 Saldo USDT: {usdt_balance}")
    logging.info(f"₿ Saldo BTC: {btc_balance}")

except BinanceAPIException as e:
    logging.error(f"❌ Error de API: {e.message}")
    exit()
except Exception as e:
    logging.error(f"❌ Error al conectar con Binance: {e}")
    exit()

# === ESTRATEGIA: SCALPING (M1) ===
def estrategia_scalping(client, symbol="BTCUSDT"):
    try:
        klines = client.get_klines(symbol=symbol, interval="1m", limit=14)
        closes = [float(k[4]) for k in klines]
        # Calcular RSI
        rsi_period = 14
        gains = [max(closes[i] - closes[i-1], 0) for i in range(1, len(closes))]
        losses = [max(closes[i-1] - closes[i], 0) for i in range(1, len(closes))]
        avg_gain = sum(gains[-rsi_period:]) / rsi_period
        avg_loss = sum(losses[-rsi_period:]) / rsi_period
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        precio = closes[-1]
        if rsi < 30:
            return {"senal": "COMPRA", "precio": precio, "modo": "scalping", "razon": "RSI bajo"}
        elif rsi > 70:
            return {"senal": "VENTA", "precio": precio, "modo": "scalping", "razon": "RSI alto"}
        return {"senal": "ESPERAR", "modo": "scalping"}
    except Exception as e:
        logging.error(f"❌ Error en scalping: {e}")
        return {"senal": "ERROR", "modo": "scalping"}

# === ESTRATEGIA: INTRADÍA (M15) ===
def estrategia_intradia(client, symbol="BTCUSDT"):
    try:
        klines = client.get_klines(symbol=symbol, interval="15m", limit=50)
        closes = [float(k[4]) for k in klines]
        sma20 = sum(closes[-20:]) / 20
        precio = closes[-1]
        if precio > sma20 * 1.005:
            return {"senal": "COMPRA", "precio": precio, "modo": "intradia", "razon": "Precio > SMA20"}
        elif precio < sma20 * 0.995:
            return {"senal": "VENTA", "precio": precio, "modo": "intradia", "razon": "Precio < SMA20"}
        return {"senal": "ESPERAR", "modo": "intradia"}
    except Exception as e:
        logging.error(f"❌ Error en intradía: {e}")
        return {"senal": "ERROR", "modo": "intradia"}

# === ESTRATEGIA: SWING (H1) ===
def estrategia_swing(client, symbol="BTCUSDT"):
    try:
        klines = client.get_klines(symbol=symbol, interval="1h", limit=100)
        closes = [float(k[4]) for k in klines]
        sma50 = sum(closes[-50:]) / 50
        sma200 = sum(closes[-200:]) / 200
        precio = closes[-1]
        if precio > sma50 > sma200:
            return {"senal": "COMPRA", "precio": precio, "modo": "swing", "razon": "Golden Cross"}
        elif precio < sma50 < sma200:
            return {"senal": "VENTA", "precio": precio, "modo": "swing", "razon": "Death Cross"}
        return {"senal": "ESPERAR", "modo": "swing"}
    except Exception as e:
        logging.error(f"❌ Error en swing: {e}")
        return {"senal": "ERROR", "modo": "swing"}

# === IMPORTAR GESTIÓN DE RIESGO Y POSICIONES ===
try:
    from risk_management import calcular_tp_sl
    from active_orders import abrir_posicion, verificar_ordenes
    TP_SL_ACTIVADO = True
    logging.info("📊 Módulos de TP/SL cargados correctamente")
except Exception as e:
    TP_SL_ACTIVADO = False
    logging.warning(f"⚠️ No se pudieron cargar TP/SL: {e}")

# === VARIABLE GLOBAL: PRECIO DE REFERENCIA PARA ALERTAS ±3% ===
precio_referencia_3pct = None

# === FUNCION: VERIFICAR ALERTA DE +3% / -3% EN EL PRECIO ===
def verificar_alerta_3pct():
    """
    Verifica si el precio de BTC/USDT subió o bajó más del 3%
    desde la última referencia.
    """
    global precio_referencia_3pct
    try:
        ticker = client.get_symbol_ticker(symbol="BTCUSDT")
        precio_actual = float(ticker['price'])
        
        # Si es la primera vez, establece el precio de referencia
        if precio_referencia_3pct is None:
            precio_referencia_3pct = precio_actual
            logging.info(f"📌 Precio de referencia inicializado para alertas ±3%: ${precio_actual:,.2f}")
            return
        
        # Calcular cambio porcentual
        cambio_pct = (precio_actual / precio_referencia_3pct - 1) * 100
        
        # Verificar si supera ±3%
        if abs(cambio_pct) >= 3.0:
            try:
                from telegram_notify import alerta_precio_3pct
                alerta_precio_3pct(cambio=cambio_pct, precio_actual=precio_actual)
                
                # Actualizar referencia después de la alerta
                precio_referencia_3pct = precio_actual
                logging.info(f"🔄 Precio de referencia actualizado (±3%): ${precio_actual:,.2f}")
            except Exception as e:
                logging.error(f"❌ Error al enviar alerta de ±3%: {e}")
    except Exception as e:
        logging.error(f"❌ Error al verificar alerta de ±3%: {e}")

# === FUNCION PARA EJECUTAR ORDENES (con validación LOT_SIZE) ===
def ejecutar_orden(senal):
    global usdt_balance, btc_balance
    try:
        symbol = "BTCUSDT"
        side = senal["senal"]
        precio = senal["precio"]
        modo = senal["modo"]
        
        # === CONFIGURAR INVERSIÓN POR MODO (ajustado a saldo y mínimo NOTIONAL) ===
        monto_usd = 6  # $6 por operación (cumple con el mínimo de $5)

        # === OBTENER REGLAS DEL PAR BTCUSDT ===
        info = client.get_symbol_info(symbol)
        filters = {f['filterType']: f for f in info['filters']}
        lot_filter = filters['LOT_SIZE']
        min_qty = Decimal(lot_filter['minQty'])
        max_qty = Decimal(lot_filter['maxQty'])
        step_size = Decimal(lot_filter['stepSize'])

        # === Calcular cantidad con precisión decimal ===
        precio_decimal = Decimal(str(precio))
        monto_decimal = Decimal(str(monto_usd))
        
        # Calcular cantidad base
        cantidad = (monto_decimal / precio_decimal)
        
        # Ajustar al múltiplo más cercano hacia abajo según step_size
        cantidad = (cantidad // step_size) * step_size
        cantidad = cantidad.quantize(step_size, rounding=ROUND_DOWN)

        # Validar tamaño
        if cantidad < min_qty:
            logging.warning(f"❌ Cantidad {cantidad} menor que minQty {min_qty}. Operación cancelada.")
            return
        if cantidad > max_qty:
            logging.warning(f"❌ Cantidad {cantidad} mayor que maxQty {max_qty}. Ajustando.")
            cantidad = max_qty

        # === VALIDAR SALDO ===
        if side == "COMPRA":
            if usdt_balance < monto_usd:
                logging.warning(f"❌ Saldo USDT insuficiente para {modo}: ${usdt_balance:.2f} < ${monto_usd}")
                return
            tipo_orden = "BUY"
        elif side == "VENTA":
            if btc_balance < float(cantidad):
                logging.warning(f"❌ Saldo BTC insuficiente para {modo}: {btc_balance:.6f} < {float(cantidad):.6f}")
                return
            tipo_orden = "SELL"
        else:
            return

        # === CREAR ORDEN ===
        orden = client.create_order(
            symbol=symbol,
            side=tipo_orden,
            type="MARKET",
            quantity=str(cantidad)  # Enviar como string
        )

        # === Convertir cantidad Decimal a float para saldos ===
        cantidad_float = float(cantidad)

        # === REGISTRO ===
        logging.info(f"✅ {side.upper()} {modo}: {cantidad_float:.6f} BTC a ${precio:,.2f}")

        # Actualizar saldos (simulado, o puedes refrescar con client.get_account())
        if side == "COMPRA":
            usdt_balance -= monto_usd
            btc_balance += cantidad_float
            # Abrir posición con TP/SL si está activado
            if TP_SL_ACTIVADO:
                abrir_posicion(symbol, cantidad_float, precio, modo)
        elif side == "VENTA":
            usdt_balance += cantidad_float * precio
            btc_balance -= cantidad_float

        # Guardar en operaciones.json
        registro = {
            "timestamp": datetime.now().isoformat(),
            "orden_id": orden['orderId'],
            "symbol": symbol,
            "side": side,
            "quantity": cantidad_float,
            "price": precio,
            "total": cantidad_float * precio,
            "modo": modo,
            "razon": senal["razon"]
        }
        with open('operaciones.json', 'a') as f:
            f.write(json.dumps(registro) + "\n")

        # === ENVIAR NOTIFICACIÓN POR TELEGRAM ===
        try:
            from telegram_notify import alerta_compra, alerta_venta
            if side == "COMPRA":
                take_profit = None
                stop_loss = None
                if TP_SL_ACTIVADO:
                    tp, sl = calcular_tp_sl(precio, modo)
                    take_profit = tp
                    stop_loss = sl
                
                alerta_compra(
                    simbolo=symbol,
                    cantidad=registro['quantity'],
                    precio=registro['price'],
                    modo=modo,
                    take_profit=take_profit,
                    stop_loss=stop_loss
                )
            elif side == "VENTA":
                alerta_venta(
                    simbolo=symbol,
                    cantidad=registro['quantity'],
                    precio=registro['price'],
                    modo=modo,
                    razon=senal["razon"]
                )
        except Exception as e:
            logging.error(f"❌ Error al enviar a Telegram: {e}")

    except Exception as e:
        logging.error(f"❌ Error al ejecutar orden: {e}")

# === BUCLE PRINCIPAL ===
if __name__ == "__main__":
    logging.info("🚀 Bot de trading con múltiples modos iniciado")
    logging.info("🔹 Scalping (M1) | 🟨 Intradía (M15) | 🟩 Swing (H1)")
    logging.info("⏰ Scalping e Intradía: 9:00 AM - 6:00 PM (México)")
    logging.info("🌙 Swing: Opera 24/7")
    logging.info("💡 Inversión ajustada: Todos los modos = $6 por operación (mínimo $5 requerido)")
    
    # === ENVIAR ALERTA DE INICIO DEL BOT ===
    try:
        from telegram_notify import alerta_inicio_bot
        alerta_inicio_bot()
    except Exception as e:
        logging.error(f"❌ Error al enviar alerta de inicio: {e}")
    
    while True:
        try:
            # === SCALPING (M1) - Solo en horario de mercado ===
            if dentro_de_horario("09:00", "18:00"):
                senal = estrategia_scalping(client)
                if senal["senal"] in ["COMPRA", "VENTA"]:
                    ejecutar_orden(senal)
                else:
                    logging.info(f"🔸 Scalping: {senal['senal']}")
            else:
                logging.info("⏳ Scalping: Fuera de horario (9:00 - 18:00)")

            # === INTRADÍA (M15) - Solo en horario de mercado ===
            if dentro_de_horario("09:00", "18:00"):
                senal = estrategia_intradia(client)
                if senal["senal"] in ["COMPRA", "VENTA"]:
                    ejecutar_orden(senal)
                else:
                    logging.info(f"🔸 Intradía: {senal['senal']}")
            else:
                logging.info("⏳ Intradía: Fuera de horario (9:00 - 18:00)")

            # === SWING (H1) - Opera 24/7 ===
            senal = estrategia_swing(client)
            if senal["senal"] in ["COMPRA", "VENTA"]:
                ejecutar_orden(senal)
            else:
                logging.info(f"🔸 Swing: {senal['senal']}")

            # === VERIFICAR TAKE PROFIT Y STOP LOSS ===
            if TP_SL_ACTIVADO:
                verificar_ordenes(client)

            # === VERIFICAR ALERTA DE ±3% EN EL PRECIO ===
            verificar_alerta_3pct()

            # Esperar antes del próximo ciclo
            time.sleep(10)
            
        except KeyboardInterrupt:
            logging.info("🛑 Bot detenido manualmente por el usuario")
            
            # === ENVIAR ALERTA DE ERROR O DETENCIÓN ===
            try:
                from telegram_notify import alerta_error
                alerta_error("Bot detenido por el usuario")
            except Exception as e:
                logging.error(f"❌ Error al enviar alerta de error: {e}")
                
            break
            
        except Exception as e:
            logging.error(f"❌ Error en el ciclo principal: {e}")
            
            # === ENVIAR ALERTA DE ERROR CRÍTICO ===
            try:
                from telegram_notify import alerta_error
                alerta_error(f"Error en ciclo principal: {str(e)[:200]}")
            except Exception as e2:
                logging.error(f"❌ Error al enviar alerta de error: {e2}")
                
            time.sleep(60)