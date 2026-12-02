"""Experimento de corte por janelas. Execute a partir de qualquer pasta."""
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import pandas as pd
import soundfile as sf

LIMIAR_PEAK_DBFS = -35
LIMIAR_STE_DBFS = -45
JANELA_MS = 20
MIN_SILENCIO_MS = 200
MARGEM_MS = 40
CROSSFADE_MS = 5
REPETICOES = 3

RAIZ = Path(__file__).resolve().parents[1]
CORPUS = RAIZ / "dados" / "MEDIA_PUBLISHED"
RESULTADOS = RAIZ / "resultados"


def retirar_dc(sinal):
    return sinal - np.mean(sinal)


def ler_gravacao(caminho):
    # O corpus inspecionado é mono PCM16. SoundFile devolve uma amostra por instante.
    sinal, taxa = sf.read(caminho, dtype="float64")
    assert sinal.ndim == 1 and sinal.size > 0, f"Esperado WAV mono com amostras: {caminho}"
    return retirar_dc(sinal), taxa


def peak(sinal, tamanho, dbfs):
    limiar = 10 ** (dbfs / 20)
    ativas = []
    for inicio in range(0, len(sinal), tamanho):
        janela = sinal[inicio:inicio + tamanho]
        pico = np.max(np.abs(janela))
        ativas.append(pico >= limiar)
    return np.array(ativas)


def ste(sinal, tamanho, dbfs):
    quadrado_medio_limite = 10 ** (dbfs / 10)
    ativas = []
    for inicio in range(0, len(sinal), tamanho):
        janela = sinal[inicio:inicio + tamanho]
        # E é a energia total. E/N é a média quadrática e sqrt(E/N) é o RMS.
        energia = np.sum(janela ** 2)
        limiar = len(janela) * quadrado_medio_limite
        ativas.append(energia >= limiar)
    return np.array(ativas)


def intervalos_de_corte(ativas, tamanho, total, taxa):
    # A última janela pode ser parcial. Medimos a duração real em amostras.
    bordas = np.flatnonzero(np.diff(~ativas, prepend=False, append=False))
    margem = round(taxa * MARGEM_MS / 1000)
    cortes = []
    for i, j in bordas.reshape(-1, 2):
        inicio, fim = int(i) * tamanho, min(int(j) * tamanho, total)
        if (fim - inicio) * 1000 >= taxa * MIN_SILENCIO_MS:
            cortes.append((inicio + margem, fim - margem))
    return cortes


def separar(sinal, cortes, taxa):
    if not cortes:
        return sinal, sinal[:0], 0
    # As margens de 40 ms garantem espaço para o fade em ambos os lados.
    n = round(taxa * CROSSFADE_MS / 1000)
    peso = np.linspace(0, 1, n)
    partes, descartes = [], []
    cursor = 0
    for inicio, fim in cortes:
        partes.append(sinal[cursor:inicio - n])
        partes.append((1 - peso) * sinal[inicio - n:inicio] + peso * sinal[fim:fim + n])
        descartes.append(sinal[inicio:fim])
        cursor = fim + n
    partes.append(sinal[cursor:])
    return np.concatenate(partes), np.concatenate(descartes), n * len(cortes)


def exportar(caminho, sinal, taxa):
    # PCM16 representa de -1 a 32767/32768. Limita só na escrita.
    maximo = 32767 / 32768
    sf.write(caminho, np.clip(sinal, -1, maximo), taxa, subtype="PCM_16")


def processar(caminho, cortes):
    sinal, taxa = ler_gravacao(caminho)
    tamanho = round(taxa * JANELA_MS / 1000)
    arquivo = caminho.relative_to(CORPUS).as_posix()
    pasta = RESULTADOS / caminho.stem
    pasta.mkdir(parents=True, exist_ok=True)
    linhas = []
    for metodo, classificar, limiar in [("peak", peak, LIMIAR_PEAK_DBFS), ("ste", ste, LIMIAR_STE_DBFS)]:
        tempos = []
        for _ in range(REPETICOES):
            inicio = perf_counter()
            ativas = classificar(sinal, tamanho, limiar)
            tempos.append(perf_counter() - inicio)

        intervalos = intervalos_de_corte(ativas, tamanho, len(sinal), taxa)
        mantido, removido, sobrepostas = separar(sinal, intervalos, taxa)
        assert len(mantido) + len(removido) + sobrepostas == len(sinal)
        exportar(pasta / f"{metodo}_processado.wav", mantido, taxa)
        exportar(pasta / f"{metodo}_removido.wav", removido, taxa)
        for primeira, fim in intervalos:
            cortes.append((arquivo, metodo, limiar, primeira, fim, primeira / taxa, fim / taxa))

        linhas.append(dict(
            arquivo=arquivo, metodo=metodo, limiar_dbfs=limiar, taxa_hz=taxa,
            janela_amostras=tamanho, repeticoes=REPETICOES, tempo_classificacao_s=median(tempos),
            amostras_originais=len(sinal), amostras_finais=len(mantido), amostras_removidas=len(removido),
            amostras_sobrepostas=sobrepostas, numero_cortes=len(intervalos),
            duracao_descartada_s=len(removido) / taxa, duracao_sobreposta_s=sobrepostas / taxa,
            duracao_original_s=len(sinal) / taxa, duracao_final_s=len(mantido) / taxa,
            reducao_pct=(1 - len(mantido) / len(sinal)) * 100,
        ))
    return linhas


if __name__ == "__main__":
    caminhos = sorted(CORPUS.rglob("*.wav"))
    if not caminhos:
        raise SystemExit(f"Nenhum WAV encontrado em {CORPUS}. Consulte o README para obter a base.")
    print(f"Gravações encontradas: {len(caminhos)}")
    medicoes, cortes = [], []
    for caminho in caminhos:
        medicoes.extend(processar(caminho, cortes))

    pd.DataFrame(medicoes).to_csv(RESULTADOS / "metricas.csv", index=False)
    colunas = ["arquivo", "metodo", "limiar_dbfs", "inicio_amostra", "fim_amostra_exclusivo",
               "inicio_s", "fim_s_exclusivo"]
    pd.DataFrame(cortes, columns=colunas).to_csv(RESULTADOS / "janelas_removidas.csv", index=False)
