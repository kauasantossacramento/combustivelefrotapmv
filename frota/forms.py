# frota/forms.py
from django import forms
from .models import Secretaria, Veiculo, Abastecimento

class SecretariaForm(forms.ModelForm):
    class Meta:
        model = Secretaria
        fields = ['nome', 'responsavel']

class VeiculoForm(forms.ModelForm):
    class Meta:
        model = Veiculo
        fields = ['secretaria', 'placa', 'modelo', 'marca', 'tipo', 'empresa']

class AbastecimentoForm(forms.ModelForm):
    class Meta:
        model = Abastecimento
        fields = ['veiculo', 'valor', 'local', 'data_abastecimento', 'descricao', 'comprovante']
        widgets = {
            'data_abastecimento': forms.DateInput(attrs={'type': 'date'}),
            'descricao': forms.Textarea(attrs={'rows':3}),
        }
