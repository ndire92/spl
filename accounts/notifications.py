from django.core.mail import send_mail
from django.conf import settings
import urllib.parse

def formater_numero_senegalais(numero):
    numero = numero.strip()
    if not numero.startswith("+"):
        if numero.startswith("0"):
            numero = "+221" + numero[1:]
        elif numero.startswith("7"):
            numero = "+221" + numero
    return numero.replace(" ", "")

def nettoyer_message(message):
    return urllib.parse.quote(message.strip())

def envoyer_whatsapp_local(numero, message):
    numero = formater_numero_senegalais(numero)
    if numero.startswith("+"):
        numero = numero[1:]  # on enlève le "+" pour l'URL WhatsApp
    message = nettoyer_message(message)
    return f"https://api.whatsapp.com/send?phone={numero}&text={message}"

def notifier_designation(designation):
    match = designation.match
    date_str = match.date_match.strftime('%A %d %B %Y à %Hh')
    lieu = match.lieu or "Non précisé"
    affiche_match = f"{match.equipe_domicile} vs {match.equipe_exterieur}"

    roles = [
        (designation.arbitre_central, "Arbitre central"),
        (designation.arbitre_assistant1, "Assistant 1"),
        (designation.arbitre_assistant2, "Assistant 2"),
        (designation.inspecteur, "Inspecteur"),
    ]
    if designation.quatrieme_arbitre:
        roles.append((designation.quatrieme_arbitre, "4ᵉ arbitre"))

    liens_envoyes = []

    for personne, role in roles:
        if personne:
            nom = personne.user.get_full_name()
            telephone = personne.user.telephone
            email = personne.user.email

            message = f"""📋 CRA Tivaouane

Bonjour {nom}, vous êtes désigné comme {role} pour :

📅 {date_str}
🏟️ {affiche_match}
📍 Lieu : {lieu}

Merci de confirmer votre présence ✅"""

            # Génération lien WhatsApp
            lien_whatsapp = ""
            if telephone:
                try:
                    lien_whatsapp = envoyer_whatsapp_local(telephone, message)
                    print(f"✅ Lien WhatsApp pour {nom} : {lien_whatsapp}")
                except Exception as e:
                    print(f"❌ Erreur WhatsApp pour {nom} : {e}")

            # Envoi email
            if email:
                try:
                    send_mail(
                        subject=f"Désignation comme {role} - CRA Tivaouane",
                        message=message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False,
                    )
                    print(f"📧 Email envoyé à {nom} ({email})")
                except Exception as e:
                    print(f"❌ Erreur Email pour {nom} : {e}")

            liens_envoyes.append((nom, lien_whatsapp or "Pas de lien WhatsApp"))

    return liens_envoyes
