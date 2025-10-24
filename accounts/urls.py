from django.urls import path, reverse_lazy
from django.contrib.auth.views import LogoutView  # ✅ CORRECT
from django.contrib.auth import views as auth_views
from .views import (
    ajouter_equipe_club,
    count_match_by_official,
    envoyer_email_match,
    register_user,
    public_register,
    telecharger_liste_matchs_pdf,
    update_user,
    load_user_form,
    delete_user,
    CustomPasswordResetView,
    admin_dashboard,
    club_dashboard,
    arbitre_dashboard,
    email_login_view,
    assesseur_dashboard,
    toggle_user_status,
    create_user
)
from accounts import views

urlpatterns = [
    
    # Auth
    path('login/', email_login_view, name='login'),
    path('register/', register_user, name='register_user'), # type: ignore
    path('inscription/', public_register, name='public_register'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    path('update/<int:user_id>/', update_user, name='update_user'),
    path('load-user-form/<int:user_id>/', load_user_form, name='load_user_form'),
    path('delete/<int:user_id>/', delete_user, name='delete_user'),

# Page pour saisir l'email
path('motdepasse/oublie/', 
     auth_views.PasswordResetView.as_view(
         template_name='registration/motdepasse_oublie.html',
         email_template_name='registration/email_reinitialisation.html',
         subject_template_name='registration/email_sujet.txt',
         success_url=reverse_lazy('password_reset_done')
     ),
     name='password_reset'),

    # Confirmation que l'email a été envoyé
    path('motdepasse/oublie/envoye/',
         auth_views.PasswordResetDoneView.as_view(
             template_name='registration/motdepasse_oublie_envoye.html'
         ),
         name='password_reset_done'),

    # Lien envoyé par email pour réinitialiser le mot de passe
    path('motdepasse/reinitialiser/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='registration/reinitialiser_motdepasse.html',
             success_url='/motdepasse/reinitialiser/reussi/'
         ),
         name='password_reset_confirm'),

    # Mot de passe réinitialisé avec succès
    path('motdepasse/reinitialiser/reussi/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='registration/motdepasse_reinitialise.html'
         ),
         name='password_reset_complete'),
    path('reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    # Dashboards
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path('club-dashboard/', club_dashboard, name='club_dashboard'),
    path('arbitre-dashboard/', arbitre_dashboard, name='arbitre_dashboard'),
    path('assesseur-dashboard/', assesseur_dashboard, name='assesseur_dashboard'),

    # Admin actions
    path('toggle/<int:user_id>/', toggle_user_status, name='toggle_user'),
    path('create/', create_user, name='create_user'),  # ← tu peux revenir à cette URL si tu préfères
    path('spl-dashboard/', views.spl_dashboard, name='spl_dashboard'),
    path('equipes/', views.liste_equipes, name='liste_equipes'),
    path('ajouter-equipe/', views.ajouter_equipe, name='ajouter_equipe'),
    path('modifier-equipe/<int:equipe_id>/', views.modifier_equipe, name='modifier_equipe'),
    path('supprimer-equipe/<int:equipe_id>/', views.supprimer_equipe, name='supprimer_equipe'),
    path('details-equipe/<int:equipe_id>/', views.details_equipe, name='details_equipe'),


    path('ajouter-match/', views.ajouter_match, name='ajouter_match'),
    path('modifier-match/<int:match_id>/', views.modifier_match, name='modifier_match'),
    path('supprimer-match/<int:match_id>/', views.supprimer_match, name='supprimer_match'),
    path('liste_match/', views.liste_match, name='liste_match'),
    path('ajouter_membre/', views.ajouter_membre, name='ajouter_membre'),
    path('club/ajouter-membre/<int:equipe_id>/', views.ajouter_membre_equipe, name='ajouter_membre_equipe'),
    path('club/ajouter-equipe/', ajouter_equipe_club, name='ajouter_equipe'),


    path('liste_membres/', views.liste_membres, name='liste_membres'),
    path('modifier-membre/<int:membre_id>/', views.modifier_membre, name='modifier_membre'),
    path('supprimer-membre/<int:membre_id>/', views.supprimer_membre, name='supprimer_membre'),
    path('membres_par_equipe/', views.membres_par_equipe, name='membres_par_equipe'),
    path('modifier-membre/<int:membre_id>/', views.modifier_membre, name='modifier_membre'),
    path('supprimer-membre/<int:membre_id>/', views.supprimer_membre, name='supprimer_membre'),
    path('pending-users/', views.admin_pending_users, name='admin_pending_users'),
    #path('match/<int:match_id>/', views.match_detail, name='match_detail'),
    path('rapport-assesseur/<int:match_id>/', views.creer_rapport_assesseur, name='creer_rapport_assesseur'),
    path('rapport-assesseur/<int:match_id>/', views.voir_rapport_assesseur, name='voir_rapport_assesseur'),
    path('rapport-match/<int:match_id>/', views.creer_rapport_match, name='creer_rapport_match'),
    path('rapports-match/', views.liste_rapports_match, name='liste_rapports_match'),
    path('rapports-assesseur/', views.liste_rapports_assesseur, name='liste_rapports_assesseur'),
    path('rapport/<int:rapport_id>/pdf/', views.rapport_match_pdf, name='rapport_match_pdf'),
    path("rapport-match/<int:match_id>/detail/", views.rapport_detail, name="rapport_detail"),
    path('count-match-by-official/<int:official_id>/', count_match_by_official, name='count_match_by_official'),
    path('telecharger-matchs/', telecharger_liste_matchs_pdf, name='telecharger_liste_matchs_pdf'),
    path('envoyer-email-match/<int:match_id>/', envoyer_email_match, name='envoyer_email_match'),






]
