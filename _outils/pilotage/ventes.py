"""Lien de ventes pour le Pilotage (25/11/2026) : chiffre une liste de ventes en pilotage/ventes-<id>.bin
(iv 12 octets + AES-256-GCM) et donne le lien https://pokeraichu.com/pilotage.html#ventes=<id>.<clé>.

Le JSON vient d'un fichier HORS du dépôt (ex. /tmp/ventes.json) :
  {"source": "<d'où viennent les ventes>",
   "frais_canal": {"<canal>": <taux entre 0 et 1>}, "frais_note": "<pourquoi ce taux, affiché sous la case>",
   "ventes": [{"ref": "<réf.>", "prix": <euros>, "date": "AAAA-MM-JJ", "canal": "<canal>", "note": "<commande, détail>"}],
   "cartes": [{"ref": "<réf. du site>", "nom": "<nom n°>", "nom_en": "…", "groupe": "Cartes", "cat": "<SAR, AR…>",
               "langue": "JP", "prix": <prix marché>, "set": "<code · nom>", "rarete": "…", "etat": "Near Mint",
               "achat": {"mode": "eur", "eur": <payé>}, "date_achat": "AAAA-MM-JJ ou null",
               "site": "<réf. de la fiche du site, facultatif>", "remarque": "…", "hors_taux": true,
               "vente": {"prix": <euros>, "date": "AAAA-MM-JJ", "canal": "<canal>", "note": "…"}}]}
cartes[].vente = carte ajoutée déjà vendue (07/12/2026) ; si la carte est déjà là (même N°, ou carte rattachée à la
       fiche « site »), sa vente et « hors_taux » passent par les lignes ordinaires. N° du Pilotage et réf. du site sont
       deux numérotations distinctes pour les cartes ajoutées après le 26/11 : pour une carte ajoutée ici, prendre un N°
       qui ne peut pas exister sur le site (ex. « FR-xxx ») et la rattacher par « site ».
scelle : [{"id": "<produit>", "creer": {…nouvelle ligne…}, "delta": {"quantite": …, "paye_total": …, "displays": …},
           "ventes": [{"n": <nombre>, "prix": <prix unitaire>, "envois": 1, "date": "AAAA-MM-JJ", "canal": null, "note": "…"}],
           "si_absent": {"id": "<produit>", "date": "AAAA-MM-JJ", "note": "…", "prix": <facultatif>},
           "corrige": [{"date": "AAAA-MM-JJ", "note": "…", "prix_avant": <facultatif>, "prix": <euros>, "canal": "<canal>"}],
           "remplace": {"quantite", "vendus", "prix_reel_moyen", "envois", "prix_u", "paye_u", "paye_total", "displays", "historique": […], "note": "…"}}]
       remplace = valeurs fixées telles quelles (récapitulatif d'Arthur, 10/12/2026) ;
       si_absent = opération appliquée seulement si cette vente n'est pas déjà dans l'historique du produit ;
       corrige = prix et canal d'une vente déjà enregistrée (07/12/2026).
cout : [{"ref": "<N° du Pilotage>", "eur": <euros>}] = prix d'achat en euros d'une carte déjà enregistrée (11/12/2026).
annule : ["<réf.>"] = ventes annulées (commande annulée) : la carte redevient en stock, et « Disponible » sur le site (10/12/2026).
hors_taux : ["<réf.>"] = cartes vendues à exclure des taux de rentabilité et de marque (restent dans le bénéfice et le CA).
prix : [{"ref": "<réf. du site>", "prix": <euros>}] = nouveau prix : le Gist du site (entrée supprimée s'il égale le prix
       publié dans data/stock.json) et toutes les cartes en stock du Pilotage rattachées à la fiche (03/12/2026).
alias_site : [{"ref": "<N° du Pilotage>", "site": "<réf. du site>", "si_present": true}] = exemplaire rattaché à une
       fiche du site à plusieurs exemplaires (son prix suit alors la fiche) ; appliqué avant les prix ; si_present = pas
       d'avertissement si le N° n'existe pas.
frais_envoi : <euros> = réglage « frais d'envoi par vente » (case cochée d'office), "frais_envoi_note" = explication.
lots : [{"id": "<nom du lot>", "paye_eur": <euros>, "note": "…", "cartes": ["<N° du Pilotage>", …]}] = achat en lot payé en
       euros : chaque carte passe en « part d'un lot » (payé réparti au prorata du prix marché) et la rentabilité du lot
       se lit sur les ventes de ses cartes additionnées (06/12/2026).
ventes, cartes, scelle, hors_taux, prix, alias_site, frais_envoi et lots sont chacune facultatives (au moins une).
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
prix, alias, lots, annule = doc.get('prix') or [], doc.get('alias_site') or [], doc.get('lots') or [], doc.get('annule') or []
cout = doc.get('cout') or []
for o in cout:
    assert str(o.get('ref', '')).strip() and isinstance(o.get('eur'), (int, float)) and o['eur'] >= 0, o
fe = doc.get('frais_envoi')
assert fe is None or (isinstance(fe, (int, float)) and 0 <= fe < 50), fe
assert all(isinstance(x, list) for x in (ventes, cartes, scelle, hors, prix, alias, lots, annule, cout)) and (cout or ventes or cartes or scelle or hors or prix or alias or lots or annule or fe is not None), 'rien à enregistrer'
for o in lots:
    assert str(o.get('id', '')).strip() and isinstance(o.get('paye_eur'), (int, float)) and o['paye_eur'] >= 0, o
    assert isinstance(o.get('cartes'), list) and o['cartes'] and all(str(r).strip() for r in o['cartes']), o
assert len({str(o['id']) for o in lots}) == len(lots), 'lot en double'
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
        assert v.get('canal') is None or v['canal'] in CANAUX, v
    sa = o.get('si_absent')
    assert sa is None or (isinstance(sa, dict) and sa.get('date') and sa.get('note')), o
    for k in o.get('corrige') or []:
        assert k.get('date') and k.get('note') and (k.get('prix') is None or (isinstance(k['prix'], (int, float)) and k['prix'] >= 0)), k
        assert k.get('canal') is None or k['canal'] in CANAUX, k
for a in cartes:
    assert str(a.get('ref', '')).strip() and str(a.get('nom', '')).strip(), a
    assert a.get('prix') is None or (isinstance(a['prix'], (int, float)) and a['prix'] >= 0), a
    ach = a.get('achat')
    assert ach is None or (ach.get('mode') == 'eur' and isinstance(ach.get('eur'), (int, float)) and ach['eur'] >= 0), a
    vt = a.get('vente')
    assert vt is None or (isinstance(vt.get('prix'), (int, float)) and vt['prix'] >= 0 and (vt.get('canal') is None or vt['canal'] in CANAUX)), a
    assert a.get('site') is None or str(a['site']).strip(), a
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
