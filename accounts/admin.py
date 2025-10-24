from ast import Match
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Equipe, MembreEquipe, Match, RapportMatch, RapportAssesseur


# --- Utilisateurs ---
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'is_staff', 'is_active']
    list_filter = ['role', 'is_staff', 'is_active']
    ordering = ['username']
    search_fields = ['username', 'email']

    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('role',)}),
    )

admin.site.register(CustomUser, CustomUserAdmin)


# --- Équipes & matchs ---
admin.site.register(Equipe)
admin.site.register(MembreEquipe)
admin.site.register(Match)




# --- Rapport de match (rempli par l’arbitre principal) ---
@admin.register(RapportMatch)
class RapportMatchAdmin(admin.ModelAdmin):
    list_display = ("match", "arbitre_a1", "match_joue", "date_rapport")
    list_filter = ("match_joue", "service_ordre_present", "secouristes_present", "delegue_present")
    search_fields = ("match__competition", "arbitre_a1__username")  # corrigé ici
    ordering = ("-date_rapport",)
    readonly_fields = ("date_rapport",)
    
    def save_model(self, request, obj, form, change):
        # Vérifier que l’arbitre correspond bien à l’arbitre principal du match
        if obj.match.arbitre_1 != obj.arbitre_a1 :  # corrigé ici
            raise ValueError("⚠️ Cet arbitre n'est pas l'arbitre principal de ce match !")
        super().save_model(request, obj, form, change)




# --- Rapport assesseur (rempli par l’assesseur désigné) ---
@admin.register(RapportAssesseur)
class RapportAssesseurAdmin(admin.ModelAdmin):
    list_display = ("match", "assesseur", "date_creation")
    list_filter = ("date_creation", "assesseur")
    search_fields = ("match__competition", "assesseur__username")
    ordering = ("-date_creation",)
    readonly_fields = ("date_creation",)

    def save_model(self, request, obj, form, change):
        # Vérifier que l'assesseur correspond bien à celui désigné dans le match
        if obj.match.assesseur != obj.assesseur:
            raise ValueError("⚠️ Cet assesseur n'est pas désigné pour ce match !")
        super().save_model(request, obj, form, change)

