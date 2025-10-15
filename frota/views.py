# frota/views.py (topo)

import os
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.db.models import Sum, Q, Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.contrib.staticfiles import finders  # para resolver arquivos estáticos (xhtml2pdf)

# ❗️NÃO importe weasyprint nem xhtml2pdf aqui em cima.
# Vamos importar dentro das funções para não derrubar o servidor se a lib não existir.


from .forms import SecretariaForm, VeiculoForm, AbastecimentoForm
from .models import Secretaria, Veiculo, Abastecimento, Emitente

# --- HELPERS PDF (cole estes dois fora de qualquer outra função) ---
def _xhtml2pdf_link_callback(uri: str, rel: str) -> str:
    """Resolve URIs para caminhos locais (media/static) quando usando xhtml2pdf."""
    if settings.MEDIA_URL and uri.startswith(settings.MEDIA_URL):
        path = os.path.join(settings.MEDIA_ROOT, uri.replace(settings.MEDIA_URL, "", 1))
        return path if os.path.isfile(path) else uri

    if settings.STATIC_URL and uri.startswith(settings.STATIC_URL):
        rel_path = uri.replace(settings.STATIC_URL, "", 1)
        found = finders.find(rel_path)
        if found:
            return found
        fallback = os.path.join(settings.STATIC_ROOT or "", rel_path)
        return fallback if os.path.isfile(fallback) else uri

    return uri  # http(s), data:, etc.


def _render_pdf_with_fallback(html: str, base_url: str, response: HttpResponse) -> HttpResponse:
    """Tenta WeasyPrint e, se indisponível, cai para xhtml2pdf."""
    # WeasyPrint (se libs existirem)
    try:
        from weasyprint import HTML
        HTML(string=html, base_url=base_url).write_pdf(response)
        return response
    except Exception:
        pass

    # xhtml2pdf (compat Linux/PA e Windows com reportlab 3.x)
    try:
        from xhtml2pdf import pisa
    except Exception as e:
        raise RuntimeError(f"Nenhum backend de PDF disponível (WeasyPrint/xhtml2pdf): {e}")

    pisa_status = pisa.CreatePDF(src=html, dest=response, link_callback=_xhtml2pdf_link_callback)
    if pisa_status.err:
        raise RuntimeError("Falha ao gerar PDF com xhtml2pdf")
    return response


# --- SUA VIEW DE RELATÓRIO (NOME E DECORATOR EXATOS) ---
@login_required
def report_pdf(request):
    inicio = request.GET.get('inicio')
    fim = request.GET.get('fim')
    secretaria_id = request.GET.get('secretaria')

    if not (inicio and fim):
        messages.error(request, 'Período inválido.')
        return redirect('dashboard')

    qs_ab = (Abastecimento.objects
             .select_related('veiculo', 'secretaria')
             .filter(data_abastecimento__range=[inicio, fim]))
    qs_vei = Veiculo.objects.all()
    secretaria = None
    if secretaria_id and secretaria_id != 'todas':
        qs_ab = qs_ab.filter(secretaria_id=secretaria_id)
        qs_vei = qs_vei.filter(secretaria_id=secretaria_id)
        secretaria = get_object_or_404(Secretaria, pk=secretaria_id)

    total_ab = qs_ab.aggregate(total=Sum('valor'))['total'] or Decimal('0.00')
    total_alugados = qs_vei.filter(tipo='ALUGADO').count()
    total_oficiais = qs_vei.filter(tipo='OFICIAL').count()
    emitente = Emitente.objects.first()

    html = render_to_string('frota/report_pdf.html', {
        'inicio': inicio, 'fim': fim,
        'secretaria': secretaria,
        'abastecimentos': qs_ab,
        'total_abastecimentos': total_ab,
        'total_alugados': total_alugados,
        'total_oficiais': total_oficiais,
        'emitente': emitente,
        'hoje': date.today(),
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="relatorio_frota.pdf"'

    try:
        return _render_pdf_with_fallback(html, request.build_absolute_uri('/'), response)
    except RuntimeError as e:
        messages.error(request, f'Não foi possível gerar o PDF neste ambiente: {e}')
        return redirect('dashboard')
    
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('dashboard')
    return render(request, 'frota/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    # Filtro por secretaria e período (padrão = mês atual)
    secretaria_id = request.GET.get('secretaria')
    hoje = date.today()
    inicio = request.GET.get('inicio') or hoje.replace(day=1).isoformat()
    fim = request.GET.get('fim') or hoje.isoformat()

    qs_ab = Abastecimento.objects.filter(data_abastecimento__range=[inicio, fim])
    qs_vei = Veiculo.objects.all()

    if secretaria_id:
        qs_ab = qs_ab.filter(secretaria_id=secretaria_id)
        qs_vei = qs_vei.filter(secretaria_id=secretaria_id)

    total_abastecimentos = qs_ab.aggregate(total=Sum('valor'))['total'] or Decimal('0.00')
    total_alugados = qs_vei.filter(tipo='ALUGADO').count()
    total_oficiais = qs_vei.filter(tipo='OFICIAL').count()

    secretarias = Secretaria.objects.all()

    context = {
        'total_abastecimentos': total_abastecimentos,
        'total_alugados': total_alugados,
        'total_oficiais': total_oficiais,
        'secretarias': secretarias,
        'secretaria_selecionada': int(secretaria_id) if secretaria_id else None,
        'inicio': inicio,
        'fim': fim,
    }
    return render(request, 'frota/dashboard.html', context)


@login_required
def secretarias_list_create(request):
    form = SecretariaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Secretaria cadastrada com sucesso.')
        return redirect('secretarias')
    secretarias = Secretaria.objects.all()
    return render(request, 'frota/secretarias_list_create.html', {'form': form, 'secretarias': secretarias})


@login_required
def secretaria_update_responsavel(request, pk):
    sec = get_object_or_404(Secretaria, pk=pk)
    form = SecretariaForm(request.POST or None, instance=sec)
    # só permitir edição do responsável
    form.fields['nome'].disabled = True
    if request.method == 'POST' and form.is_valid():
        sec.responsavel = form.cleaned_data['responsavel']
        sec.save()
        messages.success(request, 'Responsável atualizado.')
        return redirect('secretarias')
    return render(request, 'frota/secretarias_list_create.html', {'form': form, 'secretarias': Secretaria.objects.all()})


@login_required
def veiculos_list_create(request):
    form = VeiculoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        v = form.save()
        messages.success(request, f'Veículo {v.placa} cadastrado.')
        return redirect('veiculos')
    veiculos = Veiculo.objects.select_related('secretaria').all()
    return render(request, 'frota/veiculos_list_create.html', {'form': form, 'veiculos': veiculos})


@login_required
def abastecimentos_create_list(request):
    form = AbastecimentoForm(request.POST or None, request.FILES or None)
    show_recent_modal = False
    recent_for = None

    if request.method == 'POST':
        if form.is_valid():
            veiculo = form.cleaned_data['veiculo']
            # secretaria do abastecimento = secretaria do veículo
            secretaria = veiculo.secretaria

            # verificação de abastecimento recente (dia anterior)
            ontem = date.today() - timedelta(days=1)
            recente = Abastecimento.objects.filter(veiculo=veiculo, data_abastecimento=ontem).exists()
            descricao = form.cleaned_data.get('descricao', '').strip()

            if recente and not descricao:
                show_recent_modal = True
                recent_for = veiculo
                messages.warning(request, 'Abastecimento recente encontrado (ontem). Informe uma justificativa.')
            else:
                ab = form.save(commit=False)
                ab.secretaria = secretaria
                ab.save()
                messages.success(request, 'Abastecimento registrado com sucesso.')
                return redirect('abastecimentos')

    # lista paginada
    lista = Abastecimento.objects.select_related('veiculo', 'secretaria').all()
    paginator = Paginator(lista, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'frota/abastecimentos_create_list.html', {
        'form': form,
        'page_obj': page_obj,
        'show_recent_modal': show_recent_modal,
        'recent_for': recent_for,
    })
