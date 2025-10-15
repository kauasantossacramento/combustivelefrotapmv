# frota/admin.py
from django.contrib import admin
from .models import Secretaria, Veiculo, Abastecimento, Emitente

@admin.register(Secretaria)
class SecretariaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'responsavel')
    search_fields = ('nome',)

@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ('placa', 'modelo', 'marca', 'tipo', 'secretaria', 'empresa')
    list_filter = ('tipo', 'secretaria')
    search_fields = ('placa', 'modelo', 'marca', 'empresa')

@admin.register(Abastecimento)
class AbastecimentoAdmin(admin.ModelAdmin):
    list_display = ('veiculo', 'secretaria', 'valor', 'local', 'data_abastecimento', 'criado_em')
    list_filter = ('secretaria', 'veiculo__tipo', 'data_abastecimento')
    search_fields = ('veiculo__placa', 'local')

admin.site.register(Emitente)
