# telegram_notify.py
# Sistema de notificaciones por Telegram para el bot de trading
# Envía alertas de compra, venta, TP, SL y movimientos del precio

import logging
import asyncio
from telegram import Bot
import os
from datetime import datetime

# === CONFIGURACIÓN ===
# Estas variables se cargan desde Replit Secrets o .env
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Verificar que las variables estén definidas
if not TELEGRAM_TOKEN:
    print("❌ Error: TELEGRAM_TOKEN no está configurado en las variables de entorno")
if not TELEGRAM_CHAT_ID:
    print("❌ Error: TELEGRAM_CHAT_ID no está configurado en las variables de entorno")


# === FUNCION PRINCIPAL: ENVIAR MENSAJE A TELEGRAM ===
async def enviar_mensaje(texto):
    """
    Envía un mensaje a tu chat de Telegram usando el bot
    """
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("❌ No se puede enviar mensaje: Token o Chat ID faltantes")
        return False

    try:
        bot = Bot(token=TELEGRAM_TOKEN)
        await bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=texto,
            parse_mode='HTML'  # Permite usar <b>negrita</b>, <i>cursiva</i>, etc.
        )
        print("✅ Mensaje enviado a Telegram con éxito")
        return True
    except Exception as e:
        print(f"❌ Error al enviar mensaje a Telegram: {e}")
        return False


# === ALERTA: COMPRA REALIZADA ===
def alerta_compra(simbolo, cantidad, precio, modo, take_profit=None, stop_loss=None):
    """
    Envía una alerta cuando se realiza una compra
    """
    try:
        texto = f"""
🟢 <b>COMPRA REALIZADA</b> ({modo.upper()})

₿ <b>{cantidad:.6f} {simbolo}</b>
💲 Precio: <b>${precio:,.2f}</b>
🎯 Modo: <i>{modo.capitalize()}</i>
        """

        if take_profit:
            texto += f"\n✅ Take Profit: <b>${take_profit:,.2f}</b>"
        if stop_loss:
            texto += f"\n🛑 Stop Loss: <b>${stop_loss:,.2f}</b>"

        texto += f"\n🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        # Enviar mensaje
        asyncio.run(enviar_mensaje(texto))
    except Exception as e:
        print(f"❌ Error al generar alerta de compra: {e}")


# === ALERTA: VENTA REALIZADA ===
def alerta_venta(simbolo, cantidad, precio, modo, razon):
    """
    Envía una alerta cuando se realiza una venta (por TP, SL o señal)
    """
    try:
        texto = f"""
🔴 <b>VENTA REALIZADA</b> ({modo.upper()})

₿ <b>{cantidad:.6f} {simbolo}</b>
💲 Precio: <b>${precio:,.2f}</b>
📌 Razón: <i>{razon}</i>
🎯 Modo: <i>{modo.capitalize()}</i>
🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """

        asyncio.run(enviar_mensaje(texto))
    except Exception as e:
        print(f"❌ Error al generar alerta de venta: {e}")


# === ALERTA: CAMBIO MAYOR AL 3% EN EL PRECIO ===
def alerta_precio_3pct(cambio, precio_actual):
    """
    Alerta cuando el precio sube o baja más del 3%
    """
    try:
        flecha = "📈" if cambio > 0 else "📉"
        direccion = "subido" if cambio > 0 else "bajado"
        texto = f"""
{flecha} <b>ALERTA DE MOVIMIENTO MAYOR AL 3%</b> {flecha}

El precio de BTC/USDT ha {direccion} significativamente.

💰 Precio actual: <b>${precio_actual:,.2f}</b>
📊 Cambio: <b>{cambio:+.2f}%</b>
⚠️ Posible oportunidad o riesgo detectado
🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """

        asyncio.run(enviar_mensaje(texto))
    except Exception as e:
        print(f"❌ Error al generar alerta de precio: {e}")


# === ALERTA: BOT INICIADO ===
def alerta_inicio_bot():
    """
    Notifica cuando el bot se inicia
    """
    try:
        texto = f"""
🤖 <b>BOT DE TRADING INICIADO</b>

✅ El bot de trading ha comenzado a operar
📍 Modo: Demo / Testnet
🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        asyncio.run(enviar_mensaje(texto))
    except Exception as e:
        print(f"❌ Error al enviar alerta de inicio: {e}")


# === ALERTA: ERROR EN EL BOT ===
def alerta_error(mensaje):
    """
    Envía una alerta cuando ocurre un error crítico
    """
    try:
        texto = f"""
🚨 <b>ERROR EN EL BOT DE TRADING</b>

❌ {mensaje}

🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        asyncio.run(enviar_mensaje(texto))
    except Exception as e:
        print(f"❌ Error al enviar alerta de error: {e}")