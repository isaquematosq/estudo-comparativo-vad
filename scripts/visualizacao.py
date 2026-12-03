"""Desenha os cortes de Peak e STE no mesmo trecho de cada gravação."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import soundfile as sf

from processamento import CORPUS, RESULTADOS

ZOOM_S = 2
CORES = {"peak": "#D98555", "ste": "#619BC2"}


def detalhe(arquivo, medidas, cortes):
    caminho = CORPUS / arquivo
    sinal, taxa = sf.read(caminho)
    nome = caminho.stem
    inicio = max(0, int(cortes.inicio_amostra.min()) - taxa // 2) if len(cortes) else 0
    inicio = min(inicio, max(0, len(sinal) - ZOOM_S * taxa))
    fim = min(len(sinal), inicio + ZOOM_S * taxa)
    t = np.arange(inicio, fim) / taxa
    fig, eixos = plt.subplots(2, 1, sharex=True, sharey=True, figsize=(10, 5.4), layout="constrained")
    fig.suptitle(f"{nome} · detalhe dos cortes")
    for eixo, linha in zip(eixos, medidas.sort_values("metodo").itertuples()):
        metodo = linha.metodo
        eixo.plot(t, sinal[inicio:fim], lw=0.5, color="#185875", label="Áudio original")
        visiveis = cortes[(cortes.metodo == metodo) & (cortes.inicio_amostra < fim)
                          & (cortes.fim_amostra_exclusivo > inicio)]
        for i, corte in enumerate(visiveis.itertuples()):
            eixo.axvspan(max(inicio, corte.inicio_amostra) / taxa,
                         min(fim, corte.fim_amostra_exclusivo) / taxa,
                         color=CORES[metodo], alpha=0.35, lw=0,
                         label="Intervalo descartado" if i == 0 else None)
        eixo.set_title(f"{metodo.upper()} ({linha.limiar_dbfs:g} dBFS) · "
                       f"redução da duração da faixa {linha.reducao_pct:.2f}%", fontsize=11)
        eixo.set_ylabel("Amplitude (FS)")
        eixo.legend(loc="upper right", fontsize=8)
    eixos[-1].set(xlabel="Tempo no original (s)", xlim=(inicio / taxa, fim / taxa))
    destino = RESULTADOS / nome / "detalhe_cortes.png"
    fig.savefig(destino, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    dados = pd.read_csv(RESULTADOS / "metricas.csv")
    cortes = pd.read_csv(RESULTADOS / "janelas_removidas.csv")
    for arquivo, medidas in dados.groupby("arquivo"):
        detalhe(arquivo, medidas, cortes[cortes.arquivo == arquivo])


if __name__ == "__main__":
    main()
