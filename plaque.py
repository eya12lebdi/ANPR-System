import easyocr
import cv2
import re
from datetime import datetime
import pytz
import os

# Obtenir le chemin absolu du dossier où se trouve le script
script_dir = os.path.dirname(os.path.abspath(__file__))
print(f"📁 Dossier du script : {script_dir}")

# Dossier car (dans le même répertoire que le script)
dossier_car = os.path.join(script_dir, "cars")

# Vérifier si le dossier car existe
if not os.path.exists(dossier_car):
    print(f"❌ Le dossier 'car' n'existe pas à : {dossier_car}")
    print(f"📌 Création du dossier 'car'...")
    os.makedirs(dossier_car)
    print(f"✅ Dossier 'car' créé")
    print(f"⚠️ Veuillez placer votre image 'car4.jpg' dans : {dossier_car}")
    exit()

# Vérifier et charger l'image
image_path = os.path.join(dossier_car, "car3.jpg")
if not os.path.exists(image_path):
    print(f"❌ Image introuvable : {image_path}")
    print(f"📌 Assurez-vous que 'car3.jpg' est dans le dossier : {dossier_car}")

    # Lister les fichiers présents dans le dossier car
    if os.path.exists(dossier_car):
        fichiers_dans_car = os.listdir(dossier_car)
        print(f"📄 Fichiers trouvés dans 'car' : {fichiers_dans_car}")
    exit()

image = cv2.imread(image_path)
if image is None:
    print(f"❌ Erreur : Impossible de charger l'image {image_path}")
    exit()

print(f"✅ Image chargée avec succès : {image_path}")
print(f"📐 Dimensions de l'image : {image.shape}")

# Date et heure avec fuseau horaire de Tunisie
tz = pytz.timezone('Africa/Tunis')
now = datetime.now(tz)
timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
print(f"📸 Date & heure de capture : {timestamp}")

# OCR
print("🔍 Initialisation de l'OCR...")
try:
    reader = easyocr.Reader(['ar', 'en'], gpu=False)
    print("✅ OCR initialisé")
except Exception as e:
    print(f"❌ Erreur OCR : {e}")
    exit()


# Correction "تونس"
def corriger_tunisie(texte):
    corrections = ["تونس", "تونن", "تونسس", "تون", "توس", "نونس", " تونن", " تونن"]
    for mot in corrections:
        if mot in texte:
            return texte.replace(mot, "تونس")
    return texte


# Fonction pour traiter le texte OCR
def traiter_texte_ocr(text, conf):
    print(f"OCR brut : {text} (confiance: {conf:.2f})")
    text = text.replace(" ", "")
    text = corriger_tunisie(text)
    cleaned = re.sub(r'[^0-9تونس]', '', text)
    print(f"🔤 Matricule nettoyée corrigée : {cleaned}")

    match = re.match(r"(\d{1,4})تونس(\d{1,4})", cleaned)
    if match:
        partie1 = match.group(1).zfill(4)
        partie2 = "TU"
        partie3 = match.group(2).zfill(3)
        plaque_finale = f"{partie1}{partie2}{partie3}"
        return plaque_finale
    return None


# Créer un dossier pour les résultats
dossier_resultats = os.path.join(dossier_car, "resultats_ocr")
if not os.path.exists(dossier_resultats):
    os.makedirs(dossier_resultats)

    print(f"📁 Dossier créé : {dossier_resultats}")

# Traiter l'image complète avec OCR
print("\n🔍 Analyse OCR de l'image complète...")
try:
    resultats_ocr = reader.readtext(image)

    plaques_trouvees = []

    for (bbox, text, conf) in resultats_ocr:
        if conf > 0.5:  # Seulement les résultats avec une bonne confiance
            plaque = traiter_texte_ocr(text, conf)
            if plaque:
                plaques_trouvees.append(plaque)

                # Dessiner un rectangle autour du texte détecté
                (top_left, top_right, bottom_right, bottom_left) = bbox
                top_left = tuple(map(int, top_left))
                bottom_right = tuple(map(int, bottom_right))
                cv2.rectangle(image, top_left, bottom_right, (0, 255, 0), 2)

                # Ajouter le texte détecté sur l'image
                cv2.putText(image, plaque, (top_left[0], top_left[1] - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    # Afficher les résultats
    print("\n" + "=" * 50)
    print("📊 RÉSULTATS DE L'ANALYSE")
    print("=" * 50)

    if plaques_trouvees:
        print(f"✅ {len(plaques_trouvees)} plaque(s) trouvée(s) :")
        for i, plaque in enumerate(plaques_trouvees, 1):
            print(f"  {i}. {plaque}")
            print(f"     📆 Capturée le : {timestamp}")
            print(f"     📊 Statut : entre")
    else:
        print("❌ Aucune plaque d'immatriculation valide trouvée")
        print("💡 Suggestions :")
        print("   - Vérifiez que l'image contient une plaque d'immatriculation")
        print("   - Assurez-vous que la plaque est lisible")
        print("   - Essayez avec une meilleure qualité d'image")

    # Sauvegarder l'image avec les annotations
    image_annotated_path = os.path.join(dossier_resultats, "image_avec_detections.png")
    cv2.imwrite(image_annotated_path, image)
    print(f"\n💾 Image annotée sauvegardée : {image_annotated_path}")

    # Sauvegarder les résultats dans un fichier texte
    resultats_path = os.path.join(dossier_resultats, "resultats.txt")
    with open(resultats_path, 'w', encoding='utf-8') as f:
        f.write(f"Date d'analyse : {timestamp}\n")
        f.write(f"Image analysée : {image_path}\n")
        f.write("-" * 50 + "\n")
        if plaques_trouvees:
            f.write(f"Plaques trouvées : {len(plaques_trouvees)}\n")
            for i, plaque in enumerate(plaques_trouvees, 1):
                f.write(f"{i}. {plaque}\n")
                f.write(f"   Date capture : {timestamp}\n")
                f.write(f"   Statut : entre\n")
        else:
            f.write("Aucune plaque trouvée\n")
    print(f"💾 Résultats sauvegardés : {resultats_path}")

except Exception as e:
    print(f"❌ Erreur lors de l'analyse OCR : {e}")

print(f"\n✨ Analyse terminée !")
print(f"📁 Résultats dans : {dossier_resultats}")