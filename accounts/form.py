from django import forms
from accounts.models import CustomUser, Equipe,Match,MembreEquipe
from django.forms import inlineformset_factory
from .models import (
    RapportMatch,
    SanctionDisciplinaireMatch,
    EvenementButMatch,
    EvenementRemplacementMatch
)

from .models import (
    RapportAssesseur,
    SanctionDisciplinaire,
    EvenementBut,
    EvenementRemplacement
)


class UserRegistrationForm(forms.ModelForm):
    date_naissance = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=False
    )
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = CustomUser
        fields = [
            
            'first_name','last_name','email','password','role','date_naissance',
            'lieu_naissance','cra_s_cra','telephone','cin'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Interdire la création d'admin via ce formulaire
        if 'role' in self.fields:
            self.fields['role'].choices = [
                (key, label) for key, label in self.fields['role'].choices if key != 'admin'
            ]
        # Ajout de classes CSS pour styliser les champs
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-input'})



class EquipeForm(forms.ModelForm):
    class Meta:
        model = Equipe
        fields = ['nom', 'categorie']


class MatchForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = [
            'categorie', 'competition', 'ville', 'stade', 'tour', 'date', 'heure',
            'equipe_domicile', 'equipe_exterieur', 'arbitre_1', 'assistant_1', 'assistant_2',
            'officiel', 'assesseur', 'publier', 'score_a', 'score_b', 'statut'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Filtrer par rôle
        self.fields['arbitre_1'].queryset = CustomUser.objects.filter(role='arbitre')
        self.fields['assistant_1'].queryset = CustomUser.objects.filter(role='arbitre')
        self.fields['assistant_2'].queryset = CustomUser.objects.filter(role='arbitre')
        self.fields['officiel'].queryset = CustomUser.objects.filter(role='arbitre')
        self.fields['assesseur'].queryset = CustomUser.objects.filter(role='assesseur')

        # Afficher Nom + Prénom
        for field in ['arbitre_1', 'assistant_1', 'assistant_2', 'officiel', 'assesseur']:
            self.fields[field].label_from_instance = lambda obj: f"{obj.first_name} {obj.last_name}".strip() or obj.username


class MembreEquipeForm(forms.ModelForm):
    class Meta:
        model = MembreEquipe
        fields = ['equipe','nom','maillot','licence','role']
        labels = {
            'equipe': 'Équipe',
            'nom': 'Nom du membre',
            'maillot': 'N° de maillot',
            'licence': 'Numéro de licence',
            'role': 'Rôle',
        }
        widgets = {
            'equipe': forms.Select(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'maillot': forms.TextInput(attrs={'class': 'form-control'}),
            'licence': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
        }



# ------------------ FORMULAIRE PRINCIPAL ------------------

class RapportAssesseurForm(forms.ModelForm):
    class Meta:
        model = RapportAssesseur
        fields = [
            'note_arbitre_a1', 'note_assistant1', 'note_assistant2', 'note_quatrieme',
            'commentaire_a1', 'commentaire_assistant1', 'commentaire_assistant2', 'commentaire_quatrieme',
            'commentaire_general', 'incidents', 'recommandations',
        ]
        labels = {
            'note_arbitre_a1': "Note Arbitre Principal",
            'note_assistant1': "Note Assistant 1",
            'note_assistant2': "Note Assistant 2",
            'note_quatrieme': "Note 4e Officiel",
            'commentaire_a1': "Commentaire Arbitre Principal",
            'commentaire_assistant1': "Commentaire Assistant 1",
            'commentaire_assistant2': "Commentaire Assistant 2",
            'commentaire_quatrieme': "Commentaire 4e Officiel",
            'commentaire_general': "Commentaire général",
            'incidents': "Incidents survenus",
            'recommandations': "Recommandations de l'assesseur",
        }
        widgets = {
            'commentaire_a1': forms.Textarea(attrs={'rows': 2}),
            'commentaire_assistant1': forms.Textarea(attrs={'rows': 2}),
            'commentaire_assistant2': forms.Textarea(attrs={'rows': 2}),
            'commentaire_quatrieme': forms.Textarea(attrs={'rows': 2}),
            'commentaire_general': forms.Textarea(attrs={'rows': 3}),
            'incidents': forms.Textarea(attrs={'rows': 2}),
            'recommandations': forms.Textarea(attrs={'rows': 2}),
        }
class SanctionDisciplinairForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            self.fields['nom'].queryset = joueurs
            self.fields['nom'].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"



class EvenementButForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            self.fields['nom'].queryset = joueurs
            self.fields['nom'].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"



class EvenementRemplacementForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            for champ in ['joueur_sortant', 'joueur_entrant']:
                if champ in self.fields:
                    self.fields[champ].queryset = joueurs
                    self.fields[champ].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"
# ------------------ FORMSETS POUR LES EVENEMENTS ------------------

SanctionAssesseurFormSet = inlineformset_factory(
    RapportAssesseur,
    SanctionDisciplinaire,
    fields=['nom', 'type_carton', 'minute', 'motifs'],
    extra=1,
    can_delete=True
)

ButsAssesseurFormSet = inlineformset_factory(
    RapportAssesseur,
    EvenementBut,
    fields=['nom', 'minute'],
    extra=1,
    can_delete=True
)

RemplacementsAssesseurFormSet = inlineformset_factory(
    RapportAssesseur,
    EvenementRemplacement,
    fields=['joueur_sortant', 'joueur_entrant', 'minute'],
    extra=1,
    can_delete=True
)
# Pour RapportMatch
# -------------------- FORMULAIRE PRINCIPAL --------------------
from .models import RapportMatch

class RapportMatchForm(forms.ModelForm):
    class Meta:
        model = RapportMatch
        fields = [
            'arbitre_a1',
            'service_ordre_present',
            'secouristes_present',
            'delegue_present',
            'match_joue',
            'remarques_arbitre',
         
          
        ]
        labels = {
            'arbitre_a1': "Arbitre Principal",
            'service_ordre_present': "Service d'ordre présent",
            'secouristes_present': "Secouristes présents",
            'delegue_present': "Délégué présent",
            'match_joue': "Match joué",
            'remarques_arbitre': "Remarques générales",
            

         
           
        }
        widgets = {
          
          
        }

class SanctionDisciplinaireMatchForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            self.fields['nom'].queryset = joueurs
            self.fields['nom'].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"



class EvenementButMatchForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            self.fields['nom'].queryset = joueurs
            self.fields['nom'].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"



class EvenementRemplacementMatchForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        if match:
            joueurs = MembreEquipe.objects.filter(equipe__in=[match.equipe_domicile, match.equipe_exterieur])
            for champ in ['joueur_sortant', 'joueur_entrant']:
                if champ in self.fields:
                    self.fields[champ].queryset = joueurs
                    self.fields[champ].label_from_instance = lambda obj: f"{obj.nom} – Maillot {obj.maillot} – Licence {obj.licence} ({obj.equipe.nom})"
# -------------------- FORMSETS POUR LES EVENEMENTS --------------------

SanctionMatchFormSet = inlineformset_factory(
    RapportMatch,
    SanctionDisciplinaireMatch,
    form=SanctionDisciplinaireMatchForm,
    fields=['nom', 'type_carton', 'minute', 'motifs'],
    extra=1,
    
)

ButsMatchFormSet = inlineformset_factory(
    RapportMatch,
    EvenementButMatch,
    form=EvenementButMatchForm,
    fields=['nom', 'minute'],
    extra=1,
    
)

RemplacementsMatchFormSet = inlineformset_factory(
    RapportMatch,
    EvenementRemplacementMatch,
    form=EvenementRemplacementMatchForm,
    fields=['joueur_sortant', 'joueur_entrant', 'minute'],
    extra=1,
    
)