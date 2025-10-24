from django.conf import settings
from django.contrib.auth import get_user_model, authenticate, login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LogoutView
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from django.http import JsonResponse
from django.contrib.auth.forms import PasswordResetForm
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.views import View
from django.views.decorators.http import require_POST
from django.contrib import messages
from django import forms
from django.http import HttpResponse
from django.template.loader import render_to_string
import pdfkit
from datetime import date, timedelta
from django.db.models import Q
from django.utils import timezone
from django.db.models import Count
from django.db import transaction
from accounts.models import (
    CustomUser, Equipe, Match, MembreEquipe,
    RapportAssesseur, RapportMatch,
    SanctionDisciplinaireMatch, EvenementButMatch, EvenementRemplacementMatch
)

from .form import (
    ButsAssesseurFormSet, ButsMatchFormSet, EquipeForm, MatchForm, MembreEquipeForm, RemplacementsAssesseurFormSet, RemplacementsMatchFormSet, SanctionAssesseurFormSet, SanctionMatchFormSet,
    RapportAssesseurForm, RapportMatchForm, UserRegistrationForm
)
User = get_user_model()

# 🔐 Formulaire de connexion
class EmailLoginForm(forms.Form):
    email = forms.EmailField(label="Adresse email")
    password = forms.CharField(widget=forms.PasswordInput)

# 🔐 Vue de connexion personnalisée
def email_login_view(request):
    form = EmailLoginForm(request.POST or None)
    error = None

    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email']
        password = form.cleaned_data['password']
        user = authenticate(request, email=email, password=password)

        if user:
            if not user.is_active:
                error = "Ce compte est désactivé."
            else:
                login(request, user)
                next_url = request.GET.get('next')
                role = user.role
                redirect_map = {
                    'admin': '/admin-dashboard/',
                    'club': '/club-dashboard/',
                    'arbitre': '/arbitre-dashboard/',
                    'assesseur': '/assesseur-dashboard/',
                }
                return redirect(next_url or redirect_map.get(role, '/login/'))
        else:
            error = "Email ou mot de passe incorrect."

    return render(request, 'login.html', {'form': form, 'error': error})

# 🧾 Inscription d’un utilisateur (admin uniquement)
@login_required
@user_passes_test(lambda u: u.role == 'admin')
def register_user(request):
    form = UserRegistrationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email']
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Cet email est déjà utilisé.")
        else:
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.is_active = True
            user.save()
            messages.success(request, f"Utilisateur {user.username} créé avec succès.")
            return redirect('admin_dashboard')

    return render(request, 'admin/register_user.html', {'form': form})

# 🧾 Inscription libre (publique)

def public_register(request):
    form = UserRegistrationForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            email = form.cleaned_data['email']
            if CustomUser.objects.filter(email=email).exists():
                messages.error(request, "Cet email est déjà utilisé.")
            else:
                user = form.save(commit=False)
                user.set_password(form.cleaned_data['password'])

                # Interdire la création admin par inscription publique
                if form.cleaned_data['role'] == 'admin':
                    user.role = 'club'

                user.is_active = False  # activation par admin

                # Générer automatiquement username
                user.username = email

                user.save()
                messages.success(request, "✅ Inscription réussie. Votre compte sera activé par un administrateur.")
                return redirect('login')
        else:
            messages.error(request, "Veuillez corriger les erreurs ci-dessous.")

    return render(request, 'admin/public_register.html', {'form': form})


def is_admin(user):
    return user.is_authenticated and user.is_staff  # ou user.role == 'admin' si tu as un champ "role"

def is_club(user):
    return user.is_authenticated and hasattr(user, 'is_club') and user.is_club

def is_admin_or_club(user):
    return is_admin(user) or is_club(user)
# 🛡️ Vérification des rôles
def is_admin(user): return user.is_authenticated and user.role == 'admin'
def is_club(user): return user.is_authenticated and user.role == 'club'
def is_arbitre(user): return user.is_authenticated and user.role == 'arbitre'
def is_assesseur(user): return user.is_authenticated and user.role == 'assesseur'

# 📊 Dashboard admin avec filtre, recherche et pagination
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    role_filter = request.GET.get('role')
    search_query = request.GET.get('search')
    users = User.objects.all()

    if role_filter:
        users = users.filter(role=role_filter)
    if search_query:
        users = users.filter(username__icontains=search_query)

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    roles_count = {
        'admin': User.objects.filter(role='admin').count(),
        'club': User.objects.filter(role='club').count(),
        'arbitre': User.objects.filter(role='arbitre').count(),
        'assesseur': User.objects.filter(role='assesseur').count(),
    }

    return render(request, 'admin/dashboard.html', {
        'page_obj': page_obj,
        'role_filter': role_filter,
        'roles_count': roles_count,
        'search_query': search_query,
    })

# 🔄 Activer / désactiver un utilisateur
@login_required
@user_passes_test(is_admin)
def toggle_user_status(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)  # Utilise ton modèle CustomUser
    
    if request.user.id == user.id:
        messages.error(request, "Tu ne peux pas désactiver ton propre compte.")
    else:
        user.is_active = not user.is_active
        user.save()
        if user.is_active:
            messages.success(request, f"L’utilisateur {user.username} a été activé ✅.")
        else:
            messages.warning(request, f"L’utilisateur {user.username} a été désactivé ❌.")

    return redirect('admin_dashboard')  # 🔥 redirige vers le dashboard admin


@login_required
@user_passes_test(is_admin)
def update_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    form = UserRegistrationForm(request.POST or None, instance=user)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"Utilisateur {user.username} mis à jour avec succès.")
        return redirect('admin_dashboard')

    return render(request, 'admin/update_user.html', {'form': form, 'user': user})
@login_required
@user_passes_test(is_admin)
def load_user_form(request, user_id):
    user = get_object_or_404(User, id=user_id)
    form = UserRegistrationForm(instance=user)
    return render(request, 'admin/edit_user_form.html', {'form': form, 'user': user})

@login_required
@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        if request.user.id == user.id:
            messages.error(request, "Tu ne peux pas supprimer ton propre compte.")
        else:
            user.delete()
            messages.success(request, f"Utilisateur supprimé avec succès.")
        return redirect('admin_dashboard')

    return render(request, 'admin/confirm_delete.html', {'user': user})


# ➕ Création rapide d’un utilisateur (admin)
@require_POST
@login_required
@user_passes_test(is_admin)

def create_user(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')

        # Champs supplémentaires
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        telephone = request.POST.get('telephone')
        cin = request.POST.get('cin')
        date_naissance = request.POST.get('date_naissance')
        lieu_naissance = request.POST.get('lieu_naissance')
        cra_s_cra = request.POST.get('cra_s_cra')

        # Vérif des champs obligatoires
        if not all([username, email, password, role]):
            messages.error(request, "Tous les champs obligatoires doivent être remplis.")
            return redirect('admin_dashboard')

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Adresse email invalide.")
            return redirect('admin_dashboard')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Ce nom d'utilisateur existe déjà.")
            return redirect('admin_dashboard')

        # Création
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            first_name=first_name,
            last_name=last_name,
            telephone=telephone,
            cin=cin,
            lieu_naissance=lieu_naissance,
            cra_s_cra=cra_s_cra,
            is_active=True
        )

        # ✅ Gestion de la date de naissance (optionnel)
        if date_naissance:
            try:
                from datetime import datetime
                user.date_naissance = datetime.strptime(date_naissance, "%d/%m/%Y").date()
                user.save()
            except ValueError:
                messages.warning(request, "⚠️ Format de date invalide (utiliser jj/mm/aaaa).")

        messages.success(request, f"Utilisateur {user} ({role}) créé avec succès.")
        return redirect('admin_dashboard')

    messages.error(request, "Méthode non autorisée.")
    return redirect('admin_dashboard')


# 🏟️ Dashboards par rôle

@login_required
@user_passes_test(is_club)
def club_dashboard(request):
    user = request.user

    # Récupérer uniquement les équipes du club connecté
    equipes = Equipe.objects.filter(user=user)

    # Pour chaque équipe, récupérer ses membres
    membres_dict = {equipe.id: MembreEquipe.objects.filter(equipe=equipe).order_by('role', 'nom') for equipe in equipes}

    context = {
        'equipes': equipes,
        'membres_dict': membres_dict,
    }
    return render(request, 'club/dashboard.html', context)


@login_required
@user_passes_test(is_arbitre)
def arbitre_dashboard(request):
    user = request.user  # arbitre connecté

    # 🧮 Compter tous les matchs où il est impliqué
    count_arbitre = Match.objects.filter(arbitre_1=user).count()
    count_assesseur = Match.objects.filter(assesseur=user).count()
    count_assistant_1 = Match.objects.filter(assistant_1=user).count()
    count_assistant_2 = Match.objects.filter(assistant_2=user).count()
    total_matchs = count_arbitre + count_assesseur + count_assistant_1 + count_assistant_2

    # 🏆 Matchs à venir
    matchs_a_venir = Match.objects.filter(
        Q(arbitre_1=user) | Q(assistant_1=user) | Q(assistant_2=user) | Q(assesseur=user),
        statut__iexact='à venir',
        date__gte=timezone.now().date()
    ).order_by('date')

    # 🔚 Matchs déjà arbitrés
    matchs_termines = Match.objects.filter(
        Q(arbitre_1=user) | Q(assistant_1=user) | Q(assistant_2=user) | Q(assesseur=user),
        statut__iexact='terminé'
    ).order_by('-date')

    # ⚽ Équipes par catégorie
    equipes = Equipe.objects.all()
    categories = Equipe._meta.get_field('categorie').choices
    categorie = request.GET.get('categorie')
    if categorie:
        equipes = equipes.filter(categorie=categorie)

    context = {
        "equipes": equipes,
        "categories": categories,
        "count_arbitre": count_arbitre,
        "count_assesseur": count_assesseur,
        "count_assistant_1": count_assistant_1,
        "count_assistant_2": count_assistant_2,
        "total_matchs": total_matchs,
        "matchs_a_venir": matchs_a_venir,
        "matchs_termines": matchs_termines,
    }

    return render(request, "arbitre/dashboard.html", context)

    

@login_required
@login_required
@user_passes_test(is_assesseur)
def assesseur_dashboard(request):
    user = request.user  # assesseur connecté

    # 🧮 Compter tous les matchs où il est impliqué
    count_assesseur = Match.objects.filter(assesseur=user).count()
    count_arbitre_1 = Match.objects.filter(arbitre_1=user).count()
    count_assistant_1 = Match.objects.filter(assistant_1=user).count()
    count_assistant_2 = Match.objects.filter(assistant_2=user).count()
    total_matchs = count_assesseur + count_arbitre_1 + count_assistant_1 + count_assistant_2

    # 🏆 Matchs à venir pour cet assesseur
    now = timezone.now()
    matchs_a_venir = Match.objects.filter(
        assesseur=user,                 # <- uniquement le rôle assesseur
        statut__iexact='à venir',
        date__gte=now.date()            # filtrer les dates futures ou aujourd'hui
    ).order_by('date', 'heure')

    # 🔚 Matchs déjà terminés
    matchs_termines = Match.objects.filter(
        assesseur=user,
        statut__iexact='terminé'
    ).order_by('-date')

    # ⚽ Équipes par catégorie
    equipes = Equipe.objects.all()
    categories = Equipe._meta.get_field('categorie').choices
    categorie = request.GET.get('categorie')
    if categorie:
        equipes = equipes.filter(categorie=categorie)

    context = {
        "equipes": equipes,
        "categories": categories,
        "count_assesseur": count_assesseur,
        "count_arbitre_1": count_arbitre_1,
        "count_assistant_1": count_assistant_1,
        "count_assistant_2": count_assistant_2,
        "total_matchs": total_matchs,
        "matchs_a_venir": matchs_a_venir,
        "matchs_termines": matchs_termines,
    }

    return render(request, "assesseur/dashboard.html", context)

# 🔐 Réinitialisation du mot de passe
class CustomPasswordResetView(View):
    template_name = 'registration/motdepasse_oublie.html'

    def get(self, request):
        form = PasswordResetForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = PasswordResetForm(request.POST)
        reset_link = None

        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email=email).first()

            if user:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_link = request.build_absolute_uri(
                    reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
                )

                # Optionnel : envoi par email
                send_mail(
                    subject="Réinitialisation de mot de passe SPL",
                    message=f"Bonjour {user.username},\n\nVoici votre lien de réinitialisation :\n{reset_link}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=True,
                )

        return render(request, 'registration/motdepasse_oublie_envoye.html', {
            'reset_link': reset_link,
            'email': form.cleaned_data.get('email')
        })

@login_required
@user_passes_test(is_admin)
def spl_dashboard(request):
    stats = {
        'equipes': Equipe.objects.count(),
        'matchs': Match.objects.count(),
        'utilisateurs': CustomUser.objects.count(),
    }
    
    pending_users_count = CustomUser.objects.filter(is_active=False).count()

    # Si tu veux récupérer les derniers utilisateurs en attente (optionnel)
    pending_users = CustomUser.objects.filter(is_active=False)

    return render(request, 'admin/spl_dashboard.html', {
        'stats': stats,
        'pending_users_count': pending_users_count,
        'pending_users': pending_users
    })



@login_required
@user_passes_test(is_admin)
def admin_pending_users(request):
    pending_users = CustomUser.objects.filter(is_active=False)
    return render(request, 'admin/pending_users.html', {'pending_users': pending_users})
@login_required
@user_passes_test(is_admin)

def spl_dashboard(request):
    stats = {
        'equipes': Equipe.objects.count(),
        'matchs': Match.objects.count(),
        'utilisateurs': CustomUser.objects.count(),
    }
        # Utilisateurs en attente d'activation
    pending_users = CustomUser.objects.filter(is_active=False)

    today = date.today()
    vendredi = today + timedelta((4 - today.weekday()) % 7)
    dimanche = vendredi + timedelta(days=2)

    weekend_matches = Match.objects.filter(date__range=[vendredi, dimanche], publier=True)

    return render(request, 'admin/spl_dashboard.html', {
        'stats': stats,
        'weekend_matches': weekend_matches,
        'pending_users': pending_users,
    })


@login_required
@user_passes_test(is_admin_or_club)
def liste_equipes(request):
    categorie = request.GET.get('categorie')
    equipes = Equipe.objects.all()

    if categorie:
        equipes = equipes.filter(categorie=categorie)

    counts = Equipe.objects.values('categorie').annotate(total=Count('id'))
    #count_dict = {item['categorie']: item['total'] for item in counts}

    return render(request, 'admin/liste_equipes.html', {
        'equipes': equipes,
        'categories': Equipe._meta.get_field('categorie').choices,
        'categorie_active': categorie,
        #'count_dict': count_dict,
    })


@login_required
@user_passes_test(is_admin_or_club)
def ajouter_equipe(request):
    form = EquipeForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Équipe ajoutée avec succès.")
        return redirect('liste_equipes')
    return render(request, 'admin/ajouter_equipe.html', {'form': form})


# Pour les clubs
@login_required
@user_passes_test(is_club)
def ajouter_equipe_club(request):
    form = EquipeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        equipe = form.save(commit=False)
        equipe.user = request.user  # lier l'équipe au club connecté
        equipe.save()
        messages.success(request, "✅ Équipe ajoutée avec succès.")
        return redirect('club_dashboard')
    return render(request, 'club/ajouter_equipe.html', {'form': form})


# Pour l'admin
@login_required
@user_passes_test(is_admin_or_club)
def ajouter_equipe_admin(request):
    form = EquipeForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Équipe ajoutée avec succès.")
        return redirect('liste_equipes')
    return render(request, 'admin/ajouter_equipe.html', {'form': form})



def modifier_equipe(request, equipe_id):
    equipe = get_object_or_404(Equipe, id=equipe_id)
    form = EquipeForm(request.POST or None, request.FILES or None, instance=equipe)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Équipe modifiée avec succès.")
        return redirect('liste_equipes')
    return render(request, 'admin/modifier_equipe.html', {'form': form, 'equipe': equipe})


def supprimer_equipe(request, equipe_id):
    equipe = get_object_or_404(Equipe, id=equipe_id)
    if request.method == 'POST':
        equipe.delete()
        messages.success(request, "Équipe supprimée avec succès.")
        return redirect('liste_equipes')
    return render(request, 'admin/confirm_delete_equipe.html', {'equipe': equipe})

def details_equipe(request, equipe_id):
    equipe = get_object_or_404(Equipe, id=equipe_id)
    return render(request, 'admin/details_equipe.html', {'equipe': equipe})



@login_required
@user_passes_test(is_admin)
def ajouter_match(request):
    form = MatchForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Match ajouté avec succès.")
        return redirect('liste_match')
    return render(request, 'admin/ajouter_match.html', {'form': form})


@login_required
@user_passes_test(is_admin)

def liste_match(request):
    categorie = request.GET.get('categorie')
    statut = request.GET.get('statut')
    date_debut = request.GET.get('date_debut')
    date_fin = request.GET.get('date_fin')
    search = request.GET.get('search')

    matchs = Match.objects.all().order_by('-date')

    if categorie:
        matchs = matchs.filter(categorie=categorie)
    if statut:
        matchs = matchs.filter(statut=statut)
    if date_debut and date_fin:
        matchs = matchs.filter(date__range=[date_debut, date_fin])
    if search:
        matchs = matchs.filter(
            Q(equipe_domicile__nom__icontains=search) |
            Q(equipe_exterieur__nom__icontains=search)
        )

    # Compter les matchs par catégorie
    match_counts = Match.objects.values('categorie').annotate(total=Count('id'))
   

    return render(request, 'admin/liste_match.html', {
        'matchs': matchs,
        'categories': Equipe._meta.get_field('categorie').choices,
        'statuts': Match._meta.get_field('statut').choices,
    })
@login_required
@user_passes_test(is_admin)
def modifier_match(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    form = MatchForm(request.POST or None, instance=match)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Match modifié avec succès.")
        return redirect('liste_match')
    return render(request, 'admin/modifier_match.html', {'form': form, 'match': match})


@login_required
@user_passes_test(is_admin)
def supprimer_match(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    if request.method == 'POST':
        match.delete()
        messages.success(request, "Match supprimé.")
        return redirect('liste_match')
    return render(request, 'admin/confirm_delete_match.html', {'match': match})

@login_required
@user_passes_test(is_admin)
def count_match_by_official(request, official_id):
    # Récupérer l’arbitre ou l’assesseur avec cet ID
    official = get_object_or_404(User, id=official_id)

    # Compter le nombre de matchs dirigés par cet officiel
    count_arbitre = Match.objects.filter(arbitre_1=official).count()  # Arbitre principal
    count_assesseur = Match.objects.filter(assesseur=official).count()  # Assesseur

    # Vous pouvez également compter les assistants si vous le souhaitez :
    count_assistant_1 = Match.objects.filter(assistant_1=official).count()
    count_assistant_2 = Match.objects.filter(assistant_2=official).count()

    total_matchs = count_arbitre + count_assesseur + count_assistant_1 + count_assistant_2

    # Passer ces données au template
    return render(request, 'admin/official_match_count.html', {
        'official': official,
        'match_count': total_matchs,
        'count_arbitre': count_arbitre,
        'count_assesseur': count_assesseur,
        'count_assistant_1': count_assistant_1,
        'count_assistant_2': count_assistant_2
    })

@login_required
def telecharger_liste_matchs_pdf(request):
    # 🔹 Récupération de la catégorie (optionnelle)
    categorie = request.GET.get('categorie')

    # 🔹 Filtrer les matchs par catégorie si elle est définie
    if categorie:
        matchs = Match.objects.filter(categorie=categorie).order_by('-date')
    else:
        matchs = Match.objects.all().order_by('-date')

    # Création de la réponse HTTP (PDF)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="liste_matchs_{categorie or "tous"}.pdf"'

    # Mise en page
    doc = SimpleDocTemplate(response, pagesize=landscape(A4),
                            rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=20)
    elements = []
    styles = getSampleStyleSheet()

    titre_text = f"<b>📋 LISTE DES MATCHS - {categorie if categorie else 'TOUTES CATÉGORIES'}</b>"
    titre = Paragraph(titre_text, styles['Title'])
    elements.append(titre)
    elements.append(Spacer(1, 12))

    # En-têtes du tableau
    data = [[
        "📅 Date/Heure",
        "⚽ Match",
        "🧑‍⚖️ Arbitres / Assistants",
        "🏛️ CRA / S.CRA",
        "🎯 Résultat"
    ]]

    # Remplissage du tableau
    for match in matchs:
        arbitres = f"""Ar : {match.arbitre_1.first_name} {match.arbitre_1.last_name}
Aa1 : {match.assistant_1.first_name} {match.assistant_1.last_name}
Aa2 : {match.assistant_2.first_name} {match.assistant_2.last_name}
4 : {match.officiel.first_name} {match.officiel.last_name}
Assesseur : {match.assesseur.first_name} {match.assesseur.last_name}"""

        cra = f"""{match.arbitre_1.cra_s_cra or "-"}
{match.assistant_1.cra_s_cra or "-"}
{match.assistant_2.cra_s_cra or "-"}
{match.officiel.cra_s_cra or "-"}
{match.assesseur.cra_s_cra or "-"}"""

        date_heure = f"{match.date.strftime('%d/%m/%Y')}\n{match.heure.strftime('%H:%M')}\nVille:{match.ville}\nStade:{match.stade}"
        match_info = f"{match.equipe_domicile.nom}\nvs\n{match.equipe_exterieur.nom}\n{match.tour}"
        resultat = f"{match.score_a} - {match.score_b}\n{'✅ Terminé' if match.statut == 'terminé' else ('⏳ En cours' if match.statut == 'en cours' else '📅 À venir')}"

        data.append([date_heure, match_info, arbitres, cra, resultat])

    # Création du tableau
    table = Table(data, colWidths=[100, 110, 180, 100, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#004080')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.lightgrey]),
    ]))

    elements.append(table)
    doc.build(elements)

    return response

@login_required
def envoyer_email_match(request, match_id):
        # Récupérer le match
    match = get_object_or_404(Match, id=match_id)

    # Créer la liste des officiels
    officiels = [
        match.arbitre_1,
        match.assistant_1,
        match.assistant_2,
        match.officiel,
        match.assesseur,
    ]

    # Filtrer ceux qui ont un email
    emails = [officiel.email for officiel in officiels if officiel and officiel.email
]

    # Préparer le contenu de l'email
    date_heure = f"{match.date.strftime('%d/%m/%Y')} à {match.heure.strftime('%H:%M')}"
    match_info = f"{match.equipe_domicile.nom} vs {match.equipe_exterieur.nom} ({match.tour})"
    lieu = f"Ville: {match.ville}, Stade: {match.stade}"
    
    contenu_email = f"""
Bonjour,

Vous êtes désigné(e) pour le match suivant :

Arbitres / Assistants / Assesseur :
- Arbitre : {match.arbitre_1.first_name} {match.arbitre_1.last_name}
- AA1 : {match.assistant_1.first_name} {match.assistant_1.last_name}
- AA2 : {match.assistant_2.first_name} {match.assistant_2.last_name}
- 4e arbitre : {match.officiel.first_name} {match.officiel.last_name}
- Assesseur : {match.assesseur.first_name} {match.assesseur.last_name}

📅 Date/Heure : {date_heure}
⚽ Match : {match_info}
📍 Lieu : {lieu}

Merci de confirmer votre présence.

Cordialement,
CRA / S.CRA
"""

    try:
        send_mail(
            subject=f"Désignation – {match_info}",
            message=contenu_email,
            from_email="mamadou12ndir@gmail.com",  # ou ton email officiel
            recipient_list=emails,
            fail_silently=False,
        )
        messages.success(request, f"📤 Email envoyé avec succès à {len(emails)} officiels.")
    except Exception as e:
        messages.error(request, f"📨 Échec de l'envoi : {e}")

    return redirect('liste_match')  # Retour à la liste des matchs

    
def ajouter_membre(request):
    form = MembreEquipeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "✅ Membre ajouté avec succès.")
        return redirect('membres_par_equipe')
    return render(request, 'admin/ajouter_membre.html', {'form': form})

def liste_membres(request):
    membres = MembreEquipe.objects.select_related('equipe').order_by('equipe__nom', 'nom')
    return render(request, 'admin/liste_membres.html', {'membres': membres})

def modifier_membre(request, membre_id):
    membre = get_object_or_404(MembreEquipe, id=membre_id)
    form = MembreEquipeForm(request.POST or None, instance=membre)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "✅ Membre modifié avec succès.")
        return redirect('membres_par_equipe')
    return render(request, 'admin/modifier_membre.html', {'form': form, 'membre': membre})

def supprimer_membre(request, membre_id):
    membre = get_object_or_404(MembreEquipe, id=membre_id)
    if request.method == 'POST':
        membre.delete()
        messages.success(request, "🗑️ Membre supprimé avec succès.")
        return redirect('membres_par_equipe')
    return render(request, 'admin/confirm_supprimer_membre.html', {'membre': membre})

def membres_par_equipe(request):
    equipe_id = request.GET.get('equipe')
    equipes = Equipe.objects.all().order_by('nom')

    joueurs = []
    officiels = []

    if equipe_id:
        joueurs = MembreEquipe.objects.filter(
            equipe_id=equipe_id,
            role='joueur'
        ).order_by('maillot')

        officiels = MembreEquipe.objects.filter(
            equipe_id=equipe_id
        ).exclude(role='joueur').order_by('role', 'nom')

    return render(request, 'admin/membres_par_equipe.html', {
        'equipes': equipes,
        'joueurs': joueurs,
        'officiels': officiels,
        'equipe_active': int(equipe_id) if equipe_id else None,
    })

@login_required
def ajouter_membre_equipe(request, equipe_id):
    equipe = get_object_or_404(Equipe, id=equipe_id)

    # Vérifie que l'utilisateur connecté a le droit (ex : c’est son club)
    # (À adapter si tu lies user à une équipe)
    # if request.user != equipe.proprietaire:
    #     return HttpResponseForbidden("Accès non autorisé")

    if request.method == 'POST':
        form = MembreEquipeForm(request.POST)
        if form.is_valid():
            membre = form.save(commit=False)
            membre.equipe = equipe
            membre.save()
            messages.success(request, "✅ Membre ajouté avec succès.")
            return redirect('club_dashboard')
    else:
        form = MembreEquipeForm()

    return render(request, 'club/ajouter_membre.html', {
        'form': form,
        'equipe': equipe
    })


@login_required
@user_passes_test(is_arbitre)
def creer_rapport_match(request, match_id):
    match = get_object_or_404(Match, id=match_id)

    # 🔹 On filtre les arbitres et assesseurs de CE match
    arbitres_du_match = [match.arbitre_1, match.assistant_1, match.assistant_2]
    assesseurs_du_match = [match.assesseur, match.assesseur]

    # ✅ Éviter la violation de contrainte UNIQUE
    rapport = RapportMatch.objects.filter(match=match).first()
    if not rapport:
        rapport = RapportMatch.objects.create(match=match, arbitre_a1=request.user)

    joueurs_domicile = MembreEquipe.objects.filter(equipe=match.equipe_domicile)
    joueurs_exterieur = MembreEquipe.objects.filter(equipe=match.equipe_exterieur)

    if request.method == "POST":
        form = RapportMatchForm(request.POST, instance=rapport)
        sanctions_formset = SanctionMatchFormSet(request.POST, instance=rapport, prefix="sanctions")
        buts_formset = ButsMatchFormSet(request.POST, instance=rapport, prefix="buts")
        remplacements_formset = RemplacementsMatchFormSet(request.POST, instance=rapport, prefix="remplacements")

        # 🔹 On restreint les arbitres du champ au POST aussi
        form.fields['arbitre_a1'].queryset = form.fields['arbitre_a1'].queryset.filter(
            id__in=[a.id for a in arbitres_du_match if a]
        )

        if form.is_valid() and sanctions_formset.is_valid() and buts_formset.is_valid() and remplacements_formset.is_valid():
            with transaction.atomic():
                form.save()
                sanctions_formset.save()
                buts_formset.save()
                remplacements_formset.save()
            messages.success(request, "✅ Rapport du match enregistré avec succès.")
            return redirect("rapport_detail", match_id=match.id)
        else:
            messages.error(request, "⚠️ Erreur : veuillez vérifier le formulaire.")
    else:
        form = RapportMatchForm(instance=rapport)
        sanctions_formset = SanctionMatchFormSet(instance=rapport, prefix="sanctions")
        buts_formset = ButsMatchFormSet(instance=rapport, prefix="buts")
        remplacements_formset = RemplacementsMatchFormSet(instance=rapport, prefix="remplacements")

        # 🔹 Ici aussi, on limite la liste déroulante des arbitres
        form.fields['arbitre_a1'].queryset = form.fields['arbitre_a1'].queryset.filter(
            id__in=[a.id for a in arbitres_du_match if a]
        )

    return render(request, "rapport/rapport_match_form.html", {
        "match": match,
        "form": form,
        "sanctions_formset": sanctions_formset,
        "buts_formset": buts_formset,
        "remplacements_formset": remplacements_formset,
        "joueurs_domicile": joueurs_domicile,
        "joueurs_exterieur": joueurs_exterieur,
    })


    
def rapport_detail(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    rapport = get_object_or_404(RapportMatch, match=match)
    return render(request, "rapport/rapport_detail.html", {
        "match": match,
        "rapport": rapport
    })

@login_required
@user_passes_test(lambda u: u.role == "assesseur")
def creer_rapport_assesseur(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    rapport, _ = RapportAssesseur.objects.get_or_create(
        match=match,
        assesseur=request.user
    )

    if request.method == "POST":
        form = RapportAssesseurForm(request.POST, instance=rapport)
        sanctions_formset = SanctionAssesseurFormSet(request.POST, instance=rapport, prefix="sanctions")
        buts_formset = ButsAssesseurFormSet(request.POST, instance=rapport, prefix="buts")
        remplacements_formset = RemplacementsAssesseurFormSet(request.POST, instance=rapport, prefix="remplacements")

        if form.is_valid() and sanctions_formset.is_valid() and buts_formset.is_valid() and remplacements_formset.is_valid():
            with transaction.atomic():
                rapport = form.save(commit=False)
                rapport.match = match
                rapport.assesseur = request.user
                rapport.save()
                sanctions_formset.save()
                buts_formset.save()
                remplacements_formset.save()

            messages.success(request, "✅ Rapport de l’assesseur enregistré avec succès.")
            return redirect("rapport_detail", match_id=match.id)
        else:
            messages.error(request, "❌ Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = RapportAssesseurForm(instance=rapport)
        sanctions_formset = SanctionAssesseurFormSet(instance=rapport, prefix="sanctions")
        buts_formset = ButsAssesseurFormSet(instance=rapport, prefix="buts")
        remplacements_formset = RemplacementsAssesseurFormSet(instance=rapport, prefix="remplacements")

    return render(request, "rapport/rapport_assesseur_form.html", {
        "match": match,
        "form": form,
        "sanctions_formset": sanctions_formset,
        "buts_formset": buts_formset,
        "remplacements_formset": remplacements_formset,
    })
@login_required
@user_passes_test(is_assesseur)
def voir_rapport_assesseur(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    # Ici, tu récupères le rapport lié au match et le passes au template
    rapport = get_object_or_404(RapportAssesseur, match=match)
    return render(request, 'assesseur/voir_rapport.html', {'match': match, 'rapport': rapport})


@login_required
@user_passes_test(is_arbitre)  # ou enlever si tous les utilisateurs peuvent voir
def liste_rapports_match(request):
    rapports = RapportMatch.objects.all().order_by('-date_rapport')
    return render(request, 'rapport/liste_rapports_match.html', {'rapports': rapports})




@login_required
@user_passes_test(is_arbitre)  # ou enlever si tous les utilisateurs peuvent voir
def liste_rapports_assesseur(request):
    rapports = RapportMatch.objects.all().order_by('-date_rapport')
    return render(request, 'rapport/liste_rapports_match.html', {'rapports': rapports})



def rapport_match_pdf(request, rapport_id):
    rapport = get_object_or_404(RapportMatch, id=rapport_id)

    # Récupérer les sanctions, buts et remplacements liés au rapport
    sanctions_match = SanctionDisciplinaireMatch.objects.filter(rapport=rapport)
    buts_match = EvenementButMatch.objects.filter(rapport=rapport)
    remplacements_match = EvenementRemplacementMatch.objects.filter(rapport=rapport)

    context = {
        'rapport': rapport,
        'sanctions_match': sanctions_match,
        'buts_match': buts_match,
        'remplacements_match': remplacements_match,
        'delegue_nom': "kkkkkkk",  # remplacer par champ si disponible
    }

    html_string = render_to_string('rapport/rapport_match_pdf.html', context)
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'filename=rapport_match_{rapport.id}.pdf'
    return response