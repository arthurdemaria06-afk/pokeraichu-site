"""Lien de ventes pour le Pilotage (25/11/2026) : chiffre une liste de ventes en pilotage/ventes-<id>.bin
(iv 12 octets + AES-256-GCM) et donne le lien https://pokeraichu.com/pilotage.html#ventes=<id>.<clé>.

Le JSON vient d'un fichier HORS du dépôt (ex. /tmp/ventes.json) :
  {"source": "<d'où viennent les ventes>",
   "frais_canal": {"<canal>": <taux entre 0 et 1>}, "frais_note": "<pourquoi ce taux, affiché sous la case>",
   "ventes": [{"ref": "<réf.>", "prix": <euros>, "date": "AAAA-MM-JJ", "canal": "<canal>", "note": "<commande, détail>"}],
   "cartes": [{"ref": "<réf. du site>", "nom": "<nom n°>", "nom_en": "…", "groupe": "Cartes", "cat": "<SAR, AR…>",
               "langue": "JP", "prix": <prix marché>, "set": "<code · nom>", "rarete": "…", "etat": "Near Mint",
               "achat": {"mode": "eur", "eur": <payé>}, "date_achat": "AAAA-MM-JJ ou null"}]}
scelle : [{"id": "<produit>", "creer": {…nouvelle ligne…}, "delta": {"quantite": …, "paye_total": …, "displays": …},
           "ventes": [{"n": <nombre>, "prix": <prix unitaire>, "envois": 1, "date": "AAAA-MM-JJ", "canal": null, "note": "…"}]}]
hors_taux : ["<réf.>"] = cartes vendues à exclure des taux de rentabilité et de marque (restent dans le bénéfice et le CA).
prix : [{"ref": "<réf. du site>", "prix": <euros>}] = nouveau prix : le Gist du site (entrée supprimée s'il égale le prix
       publié dans data/stock.json) et toutes les cartes en stock du Pilotage rattachées à la fiche (03/12/2026).
alias_site : [{"ref": "<N° du Pilotage>", "site": "<réf. du site>"}] = exemplaire rattaché à une fiche du site à
       plusieurs exemplaires (son prix suit alors la fiche) ; appliqué avant les prix.
ventes, cartes, scelle, hors_taux, prix et alias_site sont chacune facultatives (au moins une).
(aucun chiffre réel dans ce fichier : le dépôt est public)
ref = réf. du site (ou N° du Pilotage) ; prix = ce qui reste de la vente, frais d'envoi payés par Arthur déduits ;
canal parmi CANAUX (null = à préciser) ; frais_canal (facultatif) = part du prix, entre 0 et 1.
Usage, depuis la racine du dépôt : python3 _outils/pilotage/ventes.py /tmp/ventes.json
Arthur touche le lien, relit la feuille « Ventes à enregistrer » et confirme. Le dépôt est public : seul le chiffré y
passe ; retirer le .bin une fois les ventes enregistrées."""
import os, sys, json, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

CANAUX = ['WhatsApp', 'Instagram', 'eBay', 'Vinted', 'Leboncoin', 'Whatnot', 'Cardmarket', 'Salon', 'Dépôt-vente', 'Autre']
src = sys.argv[1]
racine = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if os.path.abspath(src).startswith(racine + os.sep):
    sys.exit('Le JSON en clair ne doit pas être dans le dépôt (public) : mets-le dans /tmp.')
doc = json.load(open(src, encoding='utf-8'))
ventes, cartes, scelle, hors = doc.get('ventes') or [], doc.get('cartes') or [], doc.get('scelle') or [], doc.get('hors_taux') or []
prix, alias = doc.get('prix') or [], doc.get('alias_site') or []
assert all(isinstance(x, list) for x in (ventes, cartes, scelle, hors, prix, alias)) and (ventes or cartes or scelle or hors or prix or alias), 'rien à enregistrer'
for o in prix:
    assert str(o.get('ref', '')).strip() and isinstance(o.get('prix'), (int, float)) and o['prix'] > 0, o
assert len({str(o['ref']) for o in prix}) == len(prix), 'réf. en double dans prix'
for o in alias:
    assert str(o.get('ref', '')).strip() and str(o.get('site', '')).strip(), o
assert all(str(r).strip() for r in hors), hors
for o in scelle:
    assert isinstance(o.get('id'), str) and o['id'], o
    for v in o.get('ventes') or []:
        assert isinstance(v.get('n'), int) and v['n'] > 0 and isinstance(v.get('prix'), (int, float)) and v['prix'] >= 0, v
for a in cartes:
    assert str(a.get('ref', '')).strip() and str(a.get('nom', '')).strip(), a
    assert a.get('prix') is None or (isinstance(a['prix'], (int, float)) and a['prix'] >= 0), a
    ach = a.get('achat')
    assert ach is None or (ach.get('mode') == 'eur' and isinstance(ach.get('eur'), (int, float)) and ach['eur'] >= 0), a
for v in ventes:
    assert str(v.get('ref', '')).strip(), v
    assert isinstance(v.get('prix'), (int, float)) and v['prix'] >= 0, v
    assert v.get('canal') is None or v['canal'] in CANAUX, v   # None = canal à préciser
for cn, t in (doc.get('frais_canal') or {}).items():
    assert cn in CANAUX and 0 <= t < 1, (cn, t)
cle, iv, ident = os.urandom(32), os.urandom(12), os.urandom(6).hex()
sortie = os.path.join(racine, 'pilotage', 'ventes-%s.bin' % ident)
open(sortie, 'wb').write(iv + AESGCM(cle).encrypt(iv, json.dumps(doc, ensure_ascii=False).encode('utf-8'), None))
print(os.path.relpath(sortie, racine))
print('https://pokeraichu.com/pilotage.html#ventes=%s.%s' % (ident, base64.urlsafe_b64encode(cle).rstrip(b'=').decode()))
