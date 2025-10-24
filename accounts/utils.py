import urllib.parse

def formater_numero_senegalais(numero):
    numero = numero.strip()
    if not numero.startswith("+"):
        if numero.startswith("0"):
            numero = "+221" + numero[1:]
        elif numero.startswith("7"):
            numero = "+221" + numero
    return numero.replace(" ", "")

def envoyer_whatsapp_local(numero, message):
    numero = formater_numero_senegalais(numero)
    if numero.startswith("+"):
        numero = numero[1:]  # Enlève le "+" pour l'URL WhatsApp
    message = urllib.parse.quote(message)  # ✅ Encodage du message pour l’URL
    return f"https://api.whatsapp.com/send?phone={numero}&text={message}"
