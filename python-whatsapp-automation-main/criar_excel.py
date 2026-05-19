import pandas as pd

dados = {
    "nome": ["nicolas"],
    "telefone": ["13991509733"]
}

df = pd.DataFrame(dados)
df.to_excel("contatos.xlsx", index=False)
print("Arquivo contatos.xlsx criado com sucesso!")
