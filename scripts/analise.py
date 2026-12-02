"""Estatísticas pareadas por gravação e totais ponderados pela duração."""
import numpy as np
import pandas as pd
from processamento import RESULTADOS

dados = pd.read_csv(RESULTADOS / "metricas.csv")
assert (dados.amostras_originais == dados.amostras_finais + dados.amostras_removidas
        + dados.amostras_sobrepostas).all()
grupos = dados.groupby("metodo")
resumo = grupos[["reducao_pct", "tempo_classificacao_s"]].describe()
resumo.to_csv(RESULTADOS / "descritivas.csv")

pares = dados.pivot(index="arquivo", columns="metodo", values="reducao_pct")
assert pares[["peak", "ste"]].notna().all().all(), "Par incompleto"
pares["diferenca_pp"] = pares["ste"] - pares["peak"]
pares.to_csv(RESULTADOS / "pares.csv")
pares["diferenca_pp"].describe().to_csv(RESULTADOS / "resumo_diferencas_pp.csv")

totais = grupos[["numero_cortes", "amostras_originais", "amostras_finais", "amostras_removidas",
                 "amostras_sobrepostas", "duracao_original_s", "duracao_final_s",
                 "duracao_descartada_s", "duracao_sobreposta_s"]].sum()
totais["limiar_dbfs"] = grupos.limiar_dbfs.first()
totais["reducao_global_amostras_pct"] = 100 * (1 - totais.amostras_finais / totais.amostras_originais)
totais["reducao_global_duracao_pct"] = 100 * (1 - totais.duracao_final_s / totais.duracao_original_s)
assert np.allclose(totais.duracao_original_s - totais.duracao_final_s,
                   totais.duracao_descartada_s + totais.duracao_sobreposta_s)
totais.to_csv(RESULTADOS / "global.csv")
