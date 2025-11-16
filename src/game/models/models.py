from django.db import models
from django.conf import settings
from django.utils import timezone

User = settings.AUTH_USER_MODEL

ELEMENTS = [
    ('agua', 'Água'),
    ('fogo', 'Fogo'),
    ('planta', 'Planta'),
]

ZONE_TYPES = [
    ('neutra', 'Neutra'),
    ('bonus', 'Bônus'),
    ('perda', 'Perda'),
    ('batalha', 'Batalha'),
    ('captura', 'Captura'),
]

PARTIDA_STATES = [
    ('em_andamento', 'Em andamento'),
    ('finalizada', 'Finalizada'),
]


class Pokemon(models.Model):
    nome = models.CharField(max_length=80)
    elemento = models.CharField(max_length=10, choices=ELEMENTS)
    numero_associado = models.PositiveSmallIntegerField(unique=True)
    sprite_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return f"{self.nome} ({self.elemento})"


class Mapa(models.Model):
    nome = models.CharField(max_length=100, default="Mapa Padrão")
    tamanho_total = models.PositiveIntegerField()
    distribuicao_zonas = models.JSONField()  # lista de strings

    def zone_at(self, posicao: int):
        idx = posicao - 1
        if 0 <= idx < len(self.distribuicao_zonas):
            return self.distribuicao_zonas[idx]
        return 'neutra'

    def __str__(self):
        return self.nome


class PlayerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    berries = models.IntegerField(default=100)
    pokemon_inicial = models.ForeignKey(Pokemon, on_delete=models.SET_NULL, null=True, blank=True)
    rounds_restantes_captura = models.PositiveSmallIntegerField(default=0)
    posicao_atual = models.PositiveIntegerField(default=1)
    status_jogo = models.CharField(max_length=20, default='ativo')  # ativo, finalizado
    historico_acoes = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.berries} berries"


class Partida(models.Model):
    player = models.ForeignKey(User, on_delete=models.CASCADE, related_name='partidas')
    mapa = models.ForeignKey(Mapa, on_delete=models.PROTECT)
    rodada_limite = models.PositiveIntegerField(default=30)
    rodada_atual = models.PositiveIntegerField(default=0)
    data_inicio = models.DateTimeField(default=timezone.now)
    data_fim = models.DateTimeField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=PARTIDA_STATES, default='em_andamento')
    resumo_final = models.JSONField(blank=True, null=True)

    def finalizar(self, resumo=None):
        self.estado = 'finalizada'
        self.data_fim = timezone.now()
        self.resumo_final = resumo or {}
        self.save()

    def __str__(self):
        return f"Partida {self.id} - {self.player}"


class Batalha(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name='batalhas')
    rodada = models.PositiveIntegerField()
    player_pokemon = models.ForeignKey(Pokemon, on_delete=models.PROTECT, related_name='+')
    oponente_pokemon = models.ForeignKey(Pokemon, on_delete=models.PROTECT, related_name='+')
    houve_aposta = models.BooleanField(default=False)
    aposta_valor = models.PositiveIntegerField(default=0)
    aposta_opcoes = models.JSONField(blank=True, null=True)
    numero_sorteado = models.PositiveSmallIntegerField(blank=True, null=True)
    resultado = models.CharField(max_length=20, blank=True, null=True)
    multiplicador = models.FloatField(default=1.0)
    berries_delta = models.IntegerField(default=0)
    detalhe_elemental = models.JSONField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)


class TransacaoBerries(models.Model):
    player = models.ForeignKey(User, on_delete=models.CASCADE)
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, null=True, blank=True)
    tipo = models.CharField(max_length=30)  # 'bonus','penalidade','aposta_debito','aposta_credito','ajuste'
    valor = models.IntegerField()
    saldo_resultante = models.IntegerField()
    referencia_tipo = models.CharField(max_length=50, blank=True, null=True)
    referencia_id = models.PositiveIntegerField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)


class EventoRodada(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name='eventos')
    rodada = models.PositiveIntegerField()
    tipo_evento = models.CharField(max_length=30)  # 'movimento','zona','batalha','captura','bonus','perda','skip'
    payload = models.JSONField(blank=True, null=True)
    mensagem_usuario = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
