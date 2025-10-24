from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings
from django.core.exceptions import ValidationError



class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('club', 'Club'),
        ('arbitre', 'Arbitre'),
        ('assesseur', 'Assesseur'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='admin')

    cin = models.CharField(max_length=20, blank=True, null=True)
    date_naissance = models.DateField(blank=True, null=True)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    lieu_naissance = models.CharField(max_length=100, blank=True, null=True)
    cra_s_cra = models.CharField("CRA/S.S.CRA", max_length=100, blank=True, null=True)

    email = models.EmailField(unique=True)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.email
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

class Equipe(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    categorie = models.CharField(max_length=50, choices=[
        ('L1', 'Ligue 1'),
        ('L2', 'Ligue 2'),
        ('N1', 'Nationale 1'),
        ('N2', 'Nationale 2'),
        ('FFD1', 'Foot féminin D1'),
        ('FFD2', 'Foot féminin D2'),
        ('CL', 'Coupe de la Ligue'),
        ('CS', 'Coupe du Sénégal'),
        ('HTTC', 'HTTC'),
        ('Prel. CS', 'Préliminaires CS'),
        ('CS JUNIORS', 'CS Juniors'),
        ('CS CADETES', 'CS Cadets'),
        ('CSFF', 'CS Foot Féminin'),
    ])
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='equipes')  # propriétaire

    def __str__(self):
        return self.nom


class MembreEquipe(models.Model):
    equipe = models.ForeignKey(Equipe, on_delete=models.CASCADE, related_name='membres')
    nom = models.CharField(max_length=100)
    maillot = models.CharField(max_length=10, blank=True, null=True)
    licence = models.CharField(max_length=50)
    role = models.CharField(max_length=50, choices=[
        ('joueur', 'Joueur'),
        ('entraineur', 'Entraîneur'),
        ('assistant entraineur', 'Assistant Entraîneur'),
        ('entraineur du gardien', 'Entraîneur du gardien'),
        ('medecin', 'Médecin'),
        ('secretaire', 'Secrétaire'),
    ])

    def __str__(self):
     return f"{self.nom} – Maillot {self.maillot} – Licence {self.licence}"

    
    
CATEGORIES = [
    ('L1', 'Ligue 1'),
    ('L2', 'Ligue 2'),
    ('N1', 'Nationale 1'),
    ('N2', 'Nationale 2'),
    ('FFD1', 'Foot féminin D1'),
    ('FFD2', 'Foot féminin D2'),
    ('CL', 'Coupe de la Ligue'),
    ('CS', 'Coupe du Sénégal'),
    ('HTTC', 'HTTC'),
    ('Prel. CS', 'Préliminaires CS'),
    ('CS JUNIORS', 'CS Juniors'),
    ('CS CADETES', 'CS Cadets'),
    ('CSFF', 'CS Foot Féminin'),
]

class Match(models.Model):
    categorie = models.CharField(max_length=50, choices=CATEGORIES)
    competition = models.CharField(max_length=100)
    ville = models.CharField(max_length=100)
    stade = models.CharField(max_length=100)
    tour = models.CharField(max_length=50, blank=True)
    date = models.DateField()
    heure = models.TimeField()
    equipe_domicile = models.ForeignKey('Equipe', related_name='matchs_a', on_delete=models.CASCADE)
    equipe_exterieur = models.ForeignKey('Equipe', related_name='matchs_b', on_delete=models.CASCADE)
    arbitre_1 = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='matchs_arbitre')
    assistant_1 = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='matchs_assistant1')
    assistant_2 = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='matchs_assistant2')
    officiel = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='matchs_officiel')
    assesseur = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='matchs_assesseur')
    publier = models.BooleanField(default=False)
    score_a = models.PositiveIntegerField(default=0)
    score_b = models.PositiveIntegerField(default=0)

    statut = models.CharField(max_length=20, choices=[
    ('à venir', 'À venir'),
    ('en cours', 'En cours'),
    ('terminé', 'Terminé'),
    ], default='à venir')

    def __str__(self):

        return f"{self.equipe_domicile.nom} {self.score_a} - {self.score_b} {self.equipe_exterieur.nom} ({self.date.strftime('%d/%m/%Y')})"

# ---------------- RAPPORT ASSESSEUR ----------------

class RapportAssesseur(models.Model):
    assesseur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'assesseur'},
        related_name="rapports_assesseur"
    )
    match = models.OneToOneField(
        "Match",
        on_delete=models.CASCADE,
        related_name="rapport_assesseur"
    )
    equipe_domicile = models.ForeignKey(
        "Equipe",
        on_delete=models.CASCADE,
        related_name="rapports_assesseur_domicile",
        default=1
)

    equipe_exterieur = models.ForeignKey(
        "Equipe",
        on_delete=models.CASCADE,
        related_name="rapports_assesseur_exterieur",
        default=1
)


    note_arbitre_a1 = models.DecimalField(max_digits=4, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)], default=0)
    note_assistant1 = models.DecimalField(max_digits=4, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)], default=0)
    note_assistant2 = models.DecimalField(max_digits=4, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)], default=0)
    note_quatrieme = models.DecimalField(max_digits=4, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)], null=True, blank=True)

    commentaire_a1 = models.TextField()
    commentaire_assistant1 = models.TextField()
    commentaire_assistant2 = models.TextField()
    commentaire_quatrieme = models.TextField(blank=True)

    commentaire_general = models.TextField()
    incidents = models.TextField(blank=True)
    recommandations = models.TextField(blank=True)

    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_creation"]

    def __str__(self):
        return f"Rapport de l'assesseur {self.assesseur.username} - {self.match}"



class SanctionDisciplinaire(models.Model):
    rapport = models.ForeignKey(
        RapportAssesseur,
        on_delete=models.CASCADE,
        related_name="sanctions_assesseur"
    )
    equipe_domicile = models.ForeignKey(
        "Equipe",
        on_delete=models.CASCADE,
        related_name="sanctions_domicile_assesseur"
    )
    equipe_exterieur = models.ForeignKey(
        "Equipe",
        on_delete=models.CASCADE,
        related_name="sanctions_exterieur_assesseur"
    )
    nom = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="sanctions_joueur")
    type_carton = models.CharField(max_length=10, choices=[('jaune','🟨 Avertissement'), ('rouge','🟥 Expulsion')])
    minute = models.PositiveIntegerField()
    motifs = models.TextField(blank=True, null=True)


class EvenementBut(models.Model):
    rapport = models.ForeignKey(RapportAssesseur, on_delete=models.CASCADE, related_name="buts_assesseur")
    equipe_domicile = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="buts_domicile_assesseur")
    equipe_exterieur = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="buts_exterieur_assesseur")
    nom = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="buts_assesseur")
    minute = models.PositiveIntegerField()



class EvenementRemplacement(models.Model):
    rapport = models.ForeignKey(RapportAssesseur, on_delete=models.CASCADE, related_name="remplacements_assesseur")
    equipe_domicile = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="remplacements_domicile_assesseur")
    equipe_exterieur = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="remplacements_exterieur_assesseur")
    joueur_sortant = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="sorties_remplacement")
    joueur_entrant = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="entrées_remplacement")
    minute = models.PositiveIntegerField()  # ✅ Ajout ici
  



class RapportMatch(models.Model):
    match = models.OneToOneField('Match', on_delete=models.CASCADE, verbose_name="Match concerné")
    arbitre_a1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'arbitre'},
        verbose_name="Arbitre"
    )

    service_ordre_present = models.BooleanField(default=False)
    secouristes_present = models.BooleanField(default=False)
    delegue_present = models.BooleanField(default=False)

    match_joue = models.BooleanField(default=True)
    date_rapport = models.DateTimeField(auto_now_add=True)
    remarques_arbitre = models.TextField(blank=True, null=True)

    def __str__(self):
        # ✅ Ne mettre que des champs modèles, pas les Formsets
        return f"Rapport - {self.match} ({self.arbitre_a1})"


class SanctionDisciplinaireMatch(models.Model):
    rapport = models.ForeignKey(RapportMatch, on_delete=models.CASCADE, related_name="sanctions_match")
    equipe_domicile = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="sanctions_domicile")
    equipe_exterieur = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="sanctions_exterieur")
    nom = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="sanctions_joueur_match")
    type_carton = models.CharField(max_length=10, choices=[('jaune','🟨 Avertissement'), ('rouge','🟥 Expulsion')])
    minute = models.PositiveIntegerField()
    motifs = models.TextField(blank=True, null=True)

class EvenementButMatch(models.Model):
    rapport = models.ForeignKey(RapportMatch, on_delete=models.CASCADE, related_name="buts_match")
    equipe_domicile = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="buts_domicile")
    equipe_exterieur = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="buts_exterieur")
    nom = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="buts_joueur_match")
    minute = models.PositiveIntegerField()
    

    def __str__(self):
        # ✅ Ne jamais appeler self.rapport.ButsFormSet
        return f"But de {self.nom} ({self.minute}')"




class EvenementRemplacementMatch(models.Model):
    rapport = models.ForeignKey(RapportMatch, on_delete=models.CASCADE, related_name="remplacements_match")
    equipe_domicile = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="remplacements_domicile")
    equipe_exterieur = models.ForeignKey("Equipe", on_delete=models.CASCADE, related_name="remplacements_exterieur")
    joueur_sortant = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="remplacements_sortants")
    joueur_entrant = models.ForeignKey("MembreEquipe", on_delete=models.CASCADE, related_name="remplacements_entrants")
    minute = models.PositiveIntegerField()
    

