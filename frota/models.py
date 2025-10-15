# frota/models.py
from django.db import models

class Secretaria(models.Model):
    nome = models.CharField(max_length=150, unique=True)
    responsavel = models.CharField(max_length=150)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Emitente(models.Model):
    """Configuração (singleton) usada no PDF: prefeitura/órgão emissor"""
    nome = models.CharField(max_length=200, default='Prefeitura Municipal')
    endereco = models.CharField(max_length=255, blank=True)
    logo = models.ImageField(upload_to='logos/', blank=True, null=True)

    def __str__(self):
        return self.nome


class Veiculo(models.Model):
    TIPO_CHOICES = (
        ('OFICIAL', 'Oficial'),
        ('ALUGADO', 'Alugado'),
    )
    secretaria = models.ForeignKey(Secretaria, on_delete=models.PROTECT, related_name='veiculos')
    placa = models.CharField(max_length=10, unique=True)
    modelo = models.CharField(max_length=100)
    marca = models.CharField(max_length=100)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    empresa = models.CharField(max_length=150, blank=True, help_text='Se ALUGADO, informe a empresa')

    class Meta:
        ordering = ['placa']

    def __str__(self):
        return f'{self.placa} - {self.modelo}'


class Abastecimento(models.Model):
    veiculo = models.ForeignKey(Veiculo, on_delete=models.PROTECT, related_name='abastecimentos')
    secretaria = models.ForeignKey(Secretaria, on_delete=models.PROTECT, related_name='abastecimentos')
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    local = models.CharField(max_length=150)
    data_abastecimento = models.DateField()
    criado_em = models.DateTimeField(auto_now_add=True)
    descricao = models.TextField(blank=True)
    comprovante = models.FileField(upload_to='comprovantes/')

    class Meta:
        ordering = ['-data_abastecimento', '-criado_em']

    def __str__(self):
        return f'{self.veiculo.placa} em {self.data_abastecimento} - R$ {self.valor}'
