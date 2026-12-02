"""Figuras das gravações e do corpus a partir dos resultados do experimento."""
from shutil import copyfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import soundfile as sf

from processamento import CORPUS, RAIZ, RESULTADOS

GRAFICOS = RAIZ / "graficos"
EXEMPLO = "bmedin02"
ZOOM_S = 2
CORES = {"peak": "#D98555", "ste": "#619BC2"}


def salvar(fig, destino):
    fig.savefig(destino, dpi=300, bbox_inches="tight")
    plt.close(fig)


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
    salvar(fig, destino)
    if nome == EXEMPLO:
        copyfile(destino, GRAFICOS / "janelas_removidas.png")
        fig, eixos = plt.subplots(3, 1, sharex=True, sharey=True, figsize=(10, 6), layout="constrained")
        fig.suptitle(f"{nome} · formas de onda completas")
        for eixo, titulo in zip(eixos, ["Original", "peak", "ste"]):
            onda = sinal if titulo == "Original" else sf.read(destino.parent / f"{titulo}_processado.wav")[0]
            passo = max(1, len(onda) // 2400)
            indices = np.arange(0, len(onda), passo)
            eixo.vlines(indices / taxa, np.minimum.reduceat(onda, indices),
                        np.maximum.reduceat(onda, indices), color="#185875", lw=0.5)
            eixo.set_title(titulo.upper(), fontsize=10)
        fig.supylabel("Amplitude (FS)")
        eixos[-1].set_xlabel("Tempo em cada WAV (s)")
        salvar(fig, GRAFICOS / "formas_de_onda.png")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    dados = pd.read_csv(RESULTADOS / "metricas.csv")
    cortes = pd.read_csv(RESULTADOS / "janelas_removidas.csv")
    for arquivo, medidas in dados.groupby("arquivo"):
        detalhe(arquivo, medidas, cortes[cortes.arquivo == arquivo])
    rotulos = [f"{m.upper()} ({grupo.limiar_dbfs.iloc[0]} dBFS)" for m, grupo in dados.groupby("metodo")]
    for coluna, unidade, nome in [("reducao_pct", "Redução da duração (%)", "boxplot_reducao"),
                                  ("tempo_classificacao_s", "Tempo de classificação (s)", "tempos")]:
        fig, eixo = plt.subplots(layout="constrained")
        eixo.boxplot([grupo[coluna] for _, grupo in dados.groupby("metodo")])
        eixo.set_xticks([1, 2], rotulos)
        eixo.set_ylabel(unidade)
        salvar(fig, GRAFICOS / f"{nome}.png")
    pares = pd.read_csv(RESULTADOS / "pares.csv")
    fig, eixo = plt.subplots(layout="constrained")
    eixo.plot([0, 1], pares[["peak", "ste"]].to_numpy().T, color="#185875", alpha=0.4, marker=".")
    eixo.set_xticks([0, 1], rotulos)
    eixo.set(xlim=(-0.15, 1.15), ylabel="Redução da duração (%)", title="Comparação pareada por gravação")
    salvar(fig, GRAFICOS / "pares.png")


if __name__ == "__main__":
    main()
