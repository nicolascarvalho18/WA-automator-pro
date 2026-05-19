# 💬 WA Automator Pro — Apresentação Técnica do Projeto

## 🎯 1. Para que Serve o Projeto?
O **WA Automator Pro** é um software de automação comercial e marketing de relacionamento desenvolvido para facilitar o envio em massa de mensagens e arquivos personalizados pelo WhatsApp. O sistema foi projetado para ser **altamente ergonômico, rápido e, acima de tudo, extremamente seguro** contra os sistemas de detecção de spam do WhatsApp.

### Principais Casos de Uso:
* **Marketing e Vendas:** Disparo de campanhas promocionais com cupons ou catálogos anexados de forma automática.
* **Cobranças e Lembretes:** Envio automático de avisos de vencimento de faturas contendo o nome e o valor correto do cliente de forma dinâmica.
* **Notificações Operacionais:** Avisos de rastreamento de entregas ou alterações de status de pedidos de forma direta.
* **Atendimento Pós-Venda:** Mensagens personalizadas de acompanhamento e pesquisas de satisfação dos clientes.

---

## 🛠️ 2. Tecnologias Utilizadas e Suas Funções

O projeto foi construído utilizando as bibliotecas mais modernas da ecologia **Python 3.12**, garantindo robustez de dados e uma interface gráfica impecável:

* **Python 3.12:** Linguagem principal do projeto, escolhida pela sua excelente velocidade e vasta gama de ferramentas de automação.
* **CustomTkinter:** Framework avançado de UI que substitui o visual antigo do Tkinter por um design moderno e responsivo, contendo Dark Mode nativo, botões com cantos arredondados, transições e paleta verde de alta qualidade.
* **Pandas:** Biblioteca padrão de Ciência de Dados usada para carregar a planilha Excel, realizar a limpeza de números de telefone e gerenciar as listas de contatos com extrema performance.
* **OpenPyXL:** Motor que permite ao Pandas realizar a leitura e a escrita direta de arquivos `.xlsx` nativos do Microsoft Excel.
* **Pyperclip:** Utilizado para gerenciar a área de transferência do sistema operacional. Ele copia o texto final e injeta no WhatsApp Web instantaneamente, o que garante o envio perfeito de acentos (á, é, õ, ç) e quebras de linha sem erros de digitação.
* **PyAutoGUI:** Biblioteca de automação de teclado e mouse, utilizada para acionar comandos de envio (`Enter`) e fechamento de abas do navegador (`Ctrl + W`) de forma fluida.
* **PyWhatKit:** Biblioteca especializada em simplificar a integração inicial com o protocolo web do WhatsApp Web, abrindo as conversas instantaneamente a partir dos números de telefone.
* **PowerShell + Subprocess:** Comando nativo do Windows invocado em segundo plano pelo Python para ler arquivos físicos de qualquer extensão (imagens, PDFs, DOCX, vídeos, etc.) e copiá-los para a memória como objetos de arquivo. Isso viabilizou o envio estável de qualquer anexo via colagem automática (`Ctrl + V`).
* **JSON:** Formato de dados leve usado para salvar localmente e carregar as configurações de modelos de mensagens criados pelo usuário (`modelos.json`).

---

## 💎 3. Diferenciais Técnicos (O que o torna "Foda")

Diferente de scripts simples de disparo disponíveis na internet, este projeto conta com engenharia avançada de proteção e organização comercial:

1. **Suite Anti-Ban com Spintax Dinâmico:**
   O usuário pode escrever variações de saudação na mesma mensagem, por exemplo: `{Olá|Oi|Tudo bem?} {nome}`. A cada envio, o motor de regex do Python escolhe uma opção aleatória. Isso gera mensagens únicas para cada cliente e impede que o WhatsApp identifique os disparos como comportamento de robô.
   
2. **Jitter de Intervalo Dinâmico (Humano):**
   Adiciona uma variação aleatória de +/- 3 segundos no tempo de espera configurado pelo usuário. Um envio nunca terá o mesmo tempo de espera do outro, simulando perfeitamente a digitação humana.
   
3. **Gerenciador de Modelos (Templates):**
   Armazena as mensagens mais usadas no computador do usuário, permitindo alternar campanhas promocionais ou mensagens de cobrança em um clique sem precisar redigitar tudo.
   
4. **Relatório de Disparos em Excel:**
   Gera um relatório detalhado (`relatorio_disparos.xlsx`) que salva a lista original de contatos com o status de cada envio (Enviado com sucesso ou o motivo exato de qualquer falha) para controle da equipe comercial.
